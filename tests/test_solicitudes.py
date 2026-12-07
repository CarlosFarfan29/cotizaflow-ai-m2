import pytest

from app.db import connect_db


def test_crear_preserva_texto_y_permite_consultarlo(client):
    descripcion = "  Primera línea\nSegunda línea\t "
    response = client.post("/solicitudes", json={"descripcion": descripcion})
    assert response.status_code == 201
    solicitud = response.json()
    assert solicitud["descripcion"] == descripcion
    assert response.headers["Location"] == f"/solicitudes/{solicitud['id']}"
    assert client.get(response.headers["Location"]).json() == solicitud
    assert client.get("/solicitudes?limit=1").json()["items"] == [solicitud]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"descripcion": ""},
        {"descripcion": "\u2003\n\t"},
        {"descripcion": 12},
        {"descripcion": "x" * 4001},
        {"descripcion": "Válida", "tenant_id": 2},
    ],
)
def test_rechazar_solicitud_invalida(client, payload):
    assert client.post("/solicitudes", json=payload).status_code == 422
    assert client.get("/solicitudes").json()["items"] == []


def test_solicitud_ajena_e_inexistente(client, api_path):
    with connect_db(api_path) as db, db:
        tenant_id = db.execute(
            "INSERT INTO tenants (slug, nombre) VALUES (?, ?)", ("otra", "Otra empresa")
        ).lastrowid
        solicitud_id = db.execute(
            "INSERT INTO commercial_requests (tenant_id, descripcion, creada_en) VALUES (?, ?, ?)",
            (tenant_id, "Ajena", "2026-12-06T00:00:00Z"),
        ).lastrowid
    for id in (solicitud_id, solicitud_id + 1):
        assert client.get(f"/solicitudes/{id}").status_code == 404
    assert client.get("/solicitudes/0").status_code == 422
    assert client.get("/solicitudes?offset=-1").status_code == 422
    assert client.get("/solicitudes").json()["items"] == []
