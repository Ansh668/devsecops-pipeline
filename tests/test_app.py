import pytest
import app.app as flask_module
from app.app import app

@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(flask_module, "DB_DIR", str(tmp_path))
    monkeypatch.setattr(flask_module, "DB_PATH", str(tmp_path / "test.db"))
    flask_module.init_db()

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)

def register_user(client, username="alice", password="user123"):
    return client.post("/register", data={
        "username": username,
        "password": password,
        "confirm_password": password
    }, follow_redirects=True)

def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["database"] == "sqlite"

def test_landing_and_unauthenticated_redirect(client):
    assert client.get("/").status_code == 200
    dash = client.get("/dashboard")
    assert dash.status_code == 302
    assert "/login" in dash.headers["Location"]

def test_reserved_admin_registration_blocked(client):
    res = register_user(client, username="Admin", password="password123")
    assert b"reserved for the system administrator" in res.data

def test_new_user_registration_and_rbac_restriction(client):
    res = register_user(client, username="alice", password="mypassword")
    assert res.status_code == 200
    assert b"alice" in res.data

    admin_res = client.post("/api/admin/clear-logs")
    assert admin_res.status_code == 403

def test_admin_login_and_privileges(client):
    login(client, "admin", "admin123")
    admin_res = client.post("/api/admin/clear-logs")
    assert admin_res.status_code == 200

def test_insecure_code_blocked(client):
    register_user(client)
    res = client.post("/api/validate", json={"code": "eval('2+2')"})
    assert res.status_code == 400
    assert res.get_json()["secure"] is False

def test_interactive_pytest_runner(client):
    register_user(client)
    res = client.post("/api/run-pytest", json={
        "code": "def multiply(a, b): return a * b",
        "test_code": "def test_mul(): assert multiply(3, 4) == 12"
    })
    assert res.status_code == 200
    assert res.get_json()["passed"] is True
