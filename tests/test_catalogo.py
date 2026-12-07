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
