
from contextlib import contextmanager

import pytest
from sqlalchemy import event

from app import create_app
from app.extensions import db


@pytest.fixture
def client():
    app = create_app({"TESTING": True,
                      "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app.test_client()


@contextmanager
def count_queries():
    
    statements = []

    def before(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(db.engine, "before_cursor_execute", before)
    try:
        yield statements
    finally:
        event.remove(db.engine, "before_cursor_execute", before)


def make_product(client, sku, qty=10, price=1000):
    r = client.post("/api/v1/products", json={
        "sku": sku, "name": f"SP {sku}", "price_cents": price,
        "qty_in_stock": qty})
    assert r.status_code == 201, r.json
    return r.json


# POST /api/v1/products
def test_post_product_created(client):
    r = client.post("/api/v1/products", json={
        "sku": "ABC123", "name": "Chuot", "price_cents": 15000,
        "qty_in_stock": 5})
    assert r.status_code == 201
    assert r.json["sku"] == "ABC123"
    assert r.json["qty_in_stock"] == 5
    assert r.json["archived"] is False
    assert "id" in r.json


def test_post_product_default_stock_is_zero(client):
    r = client.post("/api/v1/products", json={
        "sku": "ABC123", "name": "Chuot", "price_cents": 15000})
    assert r.status_code == 201
    assert r.json["qty_in_stock"] == 0


def test_post_product_duplicate_sku_409(client):
    make_product(client, "ABC123")
    r = client.post("/api/v1/products", json={
        "sku": "ABC123", "name": "Khac", "price_cents": 1})
    assert r.status_code == 409


def test_post_product_validation_422(client):
    post = lambda body: client.post("/api/v1/products", json=body)  # noqa: E731
    assert post({"sku": "ab", "name": "X", "price_cents": 1}).status_code == 422
    assert post({"sku": "ABC123", "name": "X", "price_cents": -1}).status_code == 422
    assert post({"sku": "ABC123", "price_cents": 1}).status_code == 422  # thiếu name


#  GET + đếm truy vấn
def test_get_products_list_query_count_constant(client):
    for i in range(3):
        make_product(client, f"SKU{i}00")

    with count_queries() as small:
        r = client.get("/api/v1/products?page=1&size=100")
    assert r.status_code == 200 and len(r.json["items"]) == 3

    for i in range(3, 20):
        make_product(client, f"SKU{i}00")

    with count_queries() as large:
        r = client.get("/api/v1/products?page=1&size=100")
    assert len(r.json["items"]) == 20

    # 3 sản phẩm hay 20 sản phẩm đều tốn cùng số truy vấn => không có N+1
    assert len(large) == len(small), (small, large)
    # SELECT danh sách + COUNT tổng = 2 (chừa dư 1)
    assert len(large) <= 3, large


def test_get_one_product_uses_single_query(client):
    pid = make_product(client, "ABC123")["id"]
    with count_queries() as q:
        r = client.get(f"/api/v1/products/{pid}")
    assert r.status_code == 200
    assert len(q) <= 2, q


def test_get_products_pagination_and_soft_delete(client):
    ids = [make_product(client, f"SKU{i}00")["id"] for i in range(5)]
    r = client.get("/api/v1/products?page=1&size=2").json
    assert len(r["items"]) == 2 and r["total"] == 5
    assert r["page"] == 1 and r["size"] == 2

    assert client.delete(f"/api/v1/products/{ids[0]}").status_code == 204
    assert client.get(f"/api/v1/products/{ids[0]}").status_code == 404
    assert client.get("/api/v1/products").json["total"] == 4