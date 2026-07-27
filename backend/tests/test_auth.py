def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_login_success(client):
    resp = client.post("/auth/login", json={"email": "admin@bank.ai", "password": "Admin@12345"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["role"] == "ADMIN"


def test_login_failure(client):
    resp = client.post("/auth/login", json={"email": "admin@bank.ai", "password": "wrong"})
    assert resp.status_code == 401


def test_me(client, admin_token):
    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@bank.ai"
