"""Pruebas HTTP: se omiten si FastAPI no está instalado."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.deps import get_container  # noqa: E402
from app.main import app  # noqa: E402
from tests.fakes import crear_container_de_prueba  # noqa: E402


@pytest.fixture
def client():
    c, *_ = crear_container_de_prueba()
    app.dependency_overrides[get_container] = lambda: c
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").status_code == 200


def test_autores_ciclo_completo(client):
    r = client.post("/autores", json={"nombre": "Borges"})
    assert r.status_code == 201
    i = r.json()["id_autor"]
    assert client.get(f"/autores/{i}").status_code == 200
    assert client.patch(f"/autores/{i}", json={"nacionalidad": "AR"}).json()["nacionalidad"] == "AR"
    assert client.patch(f"/autores/{i}", json={}).status_code == 400
    assert client.delete(f"/autores/{i}").status_code == 200
    assert client.get(f"/autores/{i}").status_code == 404
    assert client.get(f"/autores/{i}?incluir_eliminados=true").json()["eliminado"] is True


def test_validacion_422(client):
    assert client.post("/autores", json={}).status_code == 422
    assert client.post("/libros", json={"titulo": "x", "id_autor": 99}).status_code == 422


def test_mongo_y_redis(client):
    a = client.post("/autores", json={"nombre": "A"}).json()["id_autor"]
    l = client.post("/libros", json={"titulo": "L", "id_autor": a}).json()["id_libro"]
    s = client.post("/socios", json={"nombre": "S"}).json()["id_socio"]
    e = client.post("/eventos", json={"titulo": "T", "fecha": "2026-12-20", "cupo": 5})
    assert e.status_code == 201
    r = client.post("/resenas", json={"id_libro": l, "id_socio": s, "calificacion": 5})
    assert r.status_code == 201
    assert client.delete(f"/resenas/{r.json()['id']}").status_code == 200
    rv = client.post("/reservas", json={"id_libro": l, "id_socio": s})
    assert rv.status_code == 201
    assert client.delete(f"/reservas/{rv.json()['id']}").status_code == 200
    assert client.get(f"/reservas/{rv.json()['id']}").status_code == 404


def test_panel_y_info(client):
    r = client.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "Biblioteca Multibase" in r.text
    assert client.get("/info").json()["panel"] == "/"
