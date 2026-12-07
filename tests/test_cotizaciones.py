import pytest
from fastapi.testclient import TestClient

from app.db import connect_db
from app.main import create_app


def test_subtotales_historicos_y_multiples_borradores(
    client, api_path, solicitud_id, catalogo
):
    soporte = catalogo["SOP-001"]
    cable = catalogo["CAB-001"]
    payload = {
        "solicitud_id": solicitud_id,
        "lineas": [
            {"producto_id": cable["id"], "cantidad": 3},
            {"producto_id": soporte["id"], "cantidad": 2},
        ],
    }
    response = client.post("/cotizaciones", json=payload)
    assert response.status_code == 201
    inicial = response.json()
    assert response.headers["Location"] == f"/cotizaciones/{inicial['id']}"
    assert inicial["estado"] == "borrador"
    assert inicial["subtotal_centavos"] == 32_500
    lineas = {linea["producto_id"]: linea for linea in inicial["lineas"]}
    assert lineas[soporte["id"]] == {
        "producto_id": soporte["id"],
        "cantidad": 2,
        "precio_unitario_centavos": 12_500,
        "subtotal_centavos": 25_000,
    }
    assert lineas[cable["id"]]["subtotal_centavos"] == 7_500
    with connect_db(api_path) as db, db:
        db.execute(
            "UPDATE products SET precio_unitario_centavos = ? WHERE id = ?",
            (13_000, soporte["id"]),
        )
    posterior = client.post("/cotizaciones", json=payload)
    assert posterior.status_code == 201
    assert posterior.json()["id"] != inicial["id"]
    assert posterior.json()["subtotal_centavos"] == 33_500
    assert client.get(response.headers["Location"]).json() == inicial
    listado = client.get("/cotizaciones?limit=1&offset=1")
    assert listado.status_code == 200
    assert listado.json()["items"] == [
        {k: v for k, v in inicial.items() if k != "lineas"}
    ]


def test_producto_inactivo_y_referencias_inexistentes(client, solicitud_id, catalogo):
    activo = catalogo["SOP-001"]["id"]
    inactivo = catalogo["ADA-001"]["id"]
    inexistente = max(producto["id"] for producto in catalogo.values()) + 1
    for solicitud, producto, codigo, error in (
        (solicitud_id, inactivo, 409, "producto_inactivo"),
        (solicitud_id, inexistente, 404, "producto_no_encontrado"),
        (solicitud_id + 1, activo, 404, "solicitud_no_encontrada"),
    ):
        response = client.post(
            "/cotizaciones",
            json={
                "solicitud_id": solicitud,
                "lineas": [{"producto_id": producto, "cantidad": 1}],
            },
        )
        assert response.status_code == codigo
        assert response.json()["detail"]["codigo"] == error
    assert client.get("/cotizaciones").json()["items"] == []
    assert client.get("/cotizaciones/1").status_code == 404
    assert client.get("/cotizaciones/-1").status_code == 422
    assert client.get("/cotizaciones?limit=0").status_code == 422


@pytest.mark.parametrize("cantidad", [0, -1, 1.5, 2.0, "2", True, 10_001])
def test_cantidad_entera_positiva(client, solicitud_id, catalogo, cantidad):
    response = client.post(
        "/cotizaciones",
        json={
            "solicitud_id": solicitud_id,
            "lineas": [
                {"producto_id": catalogo["SOP-001"]["id"], "cantidad": cantidad}
            ],
        },
    )
    assert response.status_code == 422
    assert client.get("/cotizaciones").json()["items"] == []


def test_lineas_e_identificadores_invalidos(client, solicitud_id, catalogo):
    linea = {"producto_id": catalogo["SOP-001"]["id"], "cantidad": 1}
    for lineas in (
        [],
        [linea, linea],
        [linea] * 101,
        [linea | {"precio_unitario_centavos": 0}],
        [linea | {"producto_id": "1"}],
        [linea | {"producto_id": 0}],
    ):
        response = client.post(
            "/cotizaciones", json={"solicitud_id": solicitud_id, "lineas": lineas}
        )
        assert response.status_code == 422
    assert (
        client.post(
            "/cotizaciones", json={"solicitud_id": True, "lineas": [linea]}
        ).status_code
        == 422
    )
    assert client.get("/cotizaciones").json()["items"] == []


def test_cotizaciones_aisladas_por_empresa(client, api_path, solicitud_id, catalogo):
    fecha = "2026-12-06T00:00:00Z"
    with connect_db(api_path) as db, db:
        tenant = db.execute(
            "INSERT INTO tenants (slug, nombre) VALUES (?, ?)", ("otra", "Otra empresa")
        ).lastrowid
        ajena = db.execute(
            "INSERT INTO commercial_requests (tenant_id, descripcion, creada_en) VALUES (?, ?, ?)",
            (tenant, "Ajena", fecha),
        ).lastrowid
        producto = db.execute(
            "INSERT INTO products (tenant_id, sku, nombre, precio_unitario_centavos) "
            "VALUES (?, ?, ?, ?)",
            (tenant, "OTRO", "Ajeno", 100),
        ).lastrowid
        cotizacion = db.execute(
            "INSERT INTO quotations (tenant_id, solicitud_id, creada_en) VALUES (?, ?, ?)",
            (tenant, ajena, fecha),
        ).lastrowid
    for solicitud, producto_id in (
        (ajena, catalogo["SOP-001"]["id"]),
        (solicitud_id, producto),
    ):
        assert (
            client.post(
                "/cotizaciones",
                json={
                    "solicitud_id": solicitud,
                    "lineas": [{"producto_id": producto_id, "cantidad": 1}],
                },
            ).status_code
            == 404
        )
    assert client.get(f"/cotizaciones/{cotizacion}").status_code == 404
    assert client.get("/cotizaciones").json()["items"] == []


def test_rollback_despues_de_insertar_primera_linea(api_path, solicitud_id, catalogo):
    with connect_db(api_path) as db, db:
        db.execute(
            "CREATE TRIGGER fallar_segunda_linea BEFORE INSERT ON quotation_lines "
            "WHEN EXISTS (SELECT 1 FROM quotation_lines WHERE cotizacion_id = NEW.cotizacion_id) "
            "BEGIN SELECT RAISE(ABORT, 'fallo de prueba'); END"
        )
    with TestClient(create_app(api_path), raise_server_exceptions=False) as client:
        response = client.post(
            "/cotizaciones",
            json={
                "solicitud_id": solicitud_id,
                "lineas": [
                    {"producto_id": catalogo[sku]["id"], "cantidad": 1}
                    for sku in ("CAB-001", "SOP-001")
                ],
            },
        )
    assert response.status_code == 500
    with connect_db(api_path) as db:
        assert db.execute("SELECT count(*) FROM quotations").fetchone()[0] == 0
        assert db.execute("SELECT count(*) FROM quotation_lines").fetchone()[0] == 0
