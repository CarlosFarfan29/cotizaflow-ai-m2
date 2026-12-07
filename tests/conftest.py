import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from scripts.crear_db import initialize_db


@pytest.fixture
def api_path(tmp_path):
    path = tmp_path / "api.sqlite3"
    initialize_db(path)
    return path


@pytest.fixture
def client(api_path):
    with TestClient(create_app(api_path)) as test_client:
        yield test_client


@pytest.fixture
def catalogo(client):
    return {
        product["sku"]: product for product in client.get("/productos").json()["items"]
    }


@pytest.fixture
def solicitud_id(client):
    response = client.post("/solicitudes", json={"descripcion": "Solicitud de prueba"})
    assert response.status_code == 201
    return response.json()["id"]
