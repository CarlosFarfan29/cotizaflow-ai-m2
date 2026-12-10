from fastapi.testclient import TestClient

from app.db import connect_db
from app.main import create_app


def test_health_y_openapi(client):
    assert client.get("/health").json() == {"estado": "ok"}
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    operaciones = {(metodo, ruta) for ruta, metodos in paths.items() for metodo in metodos}
    assert operaciones == {
        ("get", "/health"),
        ("get", "/productos"),
        ("get", "/productos/{id}"),
        ("get", "/productos/{producto_id}/estimacion"),
        ("get", "/solicitudes"),
        ("post", "/solicitudes"),
        ("get", "/solicitudes/{id}"),
        ("get", "/cotizaciones"),
        ("post", "/cotizaciones"),
        ("get", "/cotizaciones/{id}"),
    }
    assert {"201", "404", "409", "422", "503"} <= paths["/cotizaciones"]["post"][
        "responses"
    ].keys()
    assert "Location" in paths["/solicitudes"]["post"]["responses"]["201"]["headers"]


def test_base_ausente(tmp_path):
    path = tmp_path / "ausente.sqlite3"
    with TestClient(create_app(path)) as client:
        for url in ("/health", "/productos"):
            response = client.get(url)
            assert response.status_code == 503
            assert response.json()["detail"]["codigo"] == "base_no_disponible"
    assert not path.exists()


def test_base_incompleta(api_path, client):
    with connect_db(api_path) as db, db:
        db.execute("DROP TABLE quotation_lines")
    assert client.get("/health").status_code == 503
    assert client.get("/cotizaciones").status_code == 503


def test_base_bloqueada_devuelve_503_sin_guardar_solicitud(api_path, client):
    with connect_db(api_path) as db, db:
        db.execute("BEGIN IMMEDIATE")
        response = client.post(
            "/solicitudes", json={"descripcion": "No debe persistirse"}
        )
        assert response.status_code == 503
        assert response.json()["detail"]["codigo"] == "base_no_disponible"
    assert client.get("/solicitudes").json()["items"] == []
