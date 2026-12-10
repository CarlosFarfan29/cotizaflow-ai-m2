import pytest

from app.db import connect_db


def test_catalogo_listado_filtro_pagina_y_detalle(client, catalogo):
    response = client.get(
        "/productos", params={"activo": True, "limit": 1, "offset": 1}
    )
    assert response.status_code == 200
    assert response.json() == {"items": [catalogo["SOP-001"]], "limit": 1, "offset": 1}
    inactivo = catalogo["ADA-001"]
    assert client.get(f"/productos/{inactivo['id']}").json() == inactivo
    assert inactivo["activo"] is False
    assert client.get("/productos?offset=100").json()["items"] == []


@pytest.mark.parametrize(
    "url",
    [
        "/productos/0",
        "/productos/abc",
        "/productos/1.0",
        "/productos/9223372036854775808",
        "/productos?limit=101",
        "/productos?activo=otro",
    ],
)
def test_catalogo_entrada_invalida(client, url):
    assert client.get(url).status_code == 422


def test_catalogo_ajeno_e_inexistente(client, api_path):
    with connect_db(api_path) as db, db:
        tenant_id = db.execute(
            "INSERT INTO tenants (slug, nombre) VALUES (?, ?)", ("otra", "Otra empresa")
        ).lastrowid
        producto_id = db.execute(
            "INSERT INTO products (tenant_id, sku, nombre, precio_unitario_centavos) "
            "VALUES (?, ?, ?, ?)",
            (tenant_id, "AJENO", "Ajeno", 100),
        ).lastrowid
    assert client.get(f"/productos/{producto_id}").status_code == 404
    assert client.get(f"/productos/{producto_id + 1}").status_code == 404
    assert "AJENO" not in {p["sku"] for p in client.get("/productos").json()["items"]}


@pytest.mark.parametrize("cantidad", [1, 3, 10000])
def test_estimacion_producto_activo(client, catalogo, cantidad):
    producto = catalogo["CAB-001"]
    precio = producto["precio_unitario_centavos"]
    respuesta = client.get(
        f"/productos/{producto['id']}/estimacion", params={"cantidad": cantidad}
    )
    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "producto_id": producto["id"],
        "cantidad": cantidad,
        "precio_unitario_centavos": precio,
        "importe_estimado_centavos": precio * cantidad,
    }
    assert all(type(valor) is int for valor in respuesta.json().values())


@pytest.mark.parametrize("cantidad", [None, "", "0", "-1", "10001", "1.5", "1.0", "1_0", "abc"])
def test_estimacion_rechaza_cantidad_invalida(client, catalogo, cantidad):
    producto = catalogo["CAB-001"]
    parametros = {} if cantidad is None else {"cantidad": cantidad}
    respuesta = client.get(f"/productos/{producto['id']}/estimacion", params=parametros)
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["query", "cantidad"]


@pytest.mark.parametrize("producto_id", ["0", "abc", "1.0", "9223372036854775808"])
def test_estimacion_rechaza_identificador_invalido(client, producto_id):
    respuesta = client.get(f"/productos/{producto_id}/estimacion?cantidad=1")
    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["path", "producto_id"]


def test_estimacion_rechaza_producto_inactivo(client, catalogo):
    producto_id = catalogo["ADA-001"]["id"]
    respuesta = client.get(f"/productos/{producto_id}/estimacion?cantidad=1")
    assert respuesta.status_code == 409
    assert respuesta.json()["detail"]["codigo"] == "producto_inactivo"


def test_estimacion_oculta_producto_ajeno_y_rechaza_inexistente(client, api_path):
    with connect_db(api_path) as db, db:
        tenant_id = db.execute(
            "INSERT INTO tenants (slug, nombre) VALUES (?, ?)", ("otra", "Otra empresa")
        ).lastrowid
        producto_id = db.execute(
            "INSERT INTO products (tenant_id, sku, nombre, precio_unitario_centavos, activo) "
            "VALUES (?, ?, ?, ?, ?)",
            (tenant_id, "AJENO", "Ajeno", 100, 0),
        ).lastrowid

    for id_consultado in (producto_id, producto_id + 1):
        respuesta = client.get(f"/productos/{id_consultado}/estimacion?cantidad=1")
        assert respuesta.status_code == 404
        assert respuesta.json()["detail"]["codigo"] == "producto_no_encontrado"


def test_estimacion_lee_el_precio_vigente_en_cada_consulta(client, catalogo, api_path):
    producto = catalogo["CAB-001"]
    url = f"/productos/{producto['id']}/estimacion?cantidad=3"
    anterior = client.get(url)
    assert anterior.status_code == 200
    assert anterior.json()["precio_unitario_centavos"] == producto["precio_unitario_centavos"]

    nuevo_precio = producto["precio_unitario_centavos"] + 125
    with connect_db(api_path) as db, db:
        db.execute(
            "UPDATE products SET precio_unitario_centavos = ? WHERE id = ?",
            (nuevo_precio, producto["id"]),
        )
    actual = client.get(url)
    assert actual.status_code == 200
    assert actual.json()["precio_unitario_centavos"] == nuevo_precio
    assert actual.json()["importe_estimado_centavos"] == 3 * nuevo_precio


def test_estimacion_no_modifica_datos_comerciales(client, catalogo, api_path):
    producto_id = catalogo["CAB-001"]["id"]
    with connect_db(api_path) as db:
        antes = list(db.iterdump())
    assert client.get(f"/productos/{producto_id}/estimacion?cantidad=3").status_code == 200
    with connect_db(api_path) as db:
        assert list(db.iterdump()) == antes


def test_estimacion_publica_el_contrato_openapi(client):
    operacion = client.get("/openapi.json").json()["paths"][
        "/productos/{producto_id}/estimacion"
    ]["get"]
    cantidad = next(p for p in operacion["parameters"] if p["name"] == "cantidad")
    assert cantidad["in"] == "query" and cantidad["required"]
    assert cantidad["schema"]["type"] == "integer"
    assert cantidad["schema"]["minimum"] == 1
    assert cantidad["schema"]["maximum"] == 10000
    assert {"200", "404", "409", "422"} <= operacion["responses"].keys()
    assert operacion["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/EstimacionProducto"
    }
