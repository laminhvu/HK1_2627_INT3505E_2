import pytest

from app import app


@pytest.fixture(scope="module")
def client():
    return app.test_client()


@pytest.fixture(scope="module")
def headers(client):
    # Chi login 1 lan de khong ton luot rate limit cua /login
    res = client.post("/login", json={"username": "admin", "password": "admin123"})
    assert res.status_code == 200
    return {"Authorization": "Bearer " + res.get_json()["token"]}


# Lop 1: authentication
def test_no_token_returns_401(client):
    assert client.get("/products").status_code == 401


def test_bad_token_returns_401(client):
    res = client.get("/products", headers={"Authorization": "Bearer abc"})
    assert res.status_code == 401


def test_with_token_returns_200(client, headers):
    assert client.get("/products", headers=headers).status_code == 200


# Lop 2: security headers
def test_security_headers(client):
    res = client.get("/healthz")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert "Content-Security-Policy" in res.headers


# Lop 4: input validation
def test_missing_field_returns_422(client, headers):
    res = client.post("/products", json={"name": "x"}, headers=headers)
    assert res.status_code == 422


def test_wrong_type_returns_422(client, headers):
    res = client.post("/products", json={"name": "x", "price": "abc"}, headers=headers)
    assert res.status_code == 422


def test_valid_product_returns_201(client, headers):
    res = client.post("/products", json={"name": "Mouse", "price": 20}, headers=headers)
    assert res.status_code == 201


# Lop 3: rate limiting (de cuoi cung vi no lam het luot login)
def test_login_rate_limit_returns_429(client):
    codes = [
        client.post("/login", json={"username": "admin", "password": "sai"}).status_code
        for _ in range(7)
    ]
    assert 429 in codes
