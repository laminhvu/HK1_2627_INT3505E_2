from app import app


def test_healthz():
    res = app.test_client().get("/healthz")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_create_product_missing_field():
    res = app.test_client().post("/products", json={"name": "x"})
    assert res.status_code == 400
