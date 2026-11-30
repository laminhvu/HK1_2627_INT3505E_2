import datetime
import hmac
import os
from functools import wraps

import jwt
from flask import Flask, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from marshmallow import Schema, ValidationError, fields, validate

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-me")

Talisman(
    app,
    force_https=False,
    content_security_policy={"default-src": "'self'"},
)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["100 per minute"],
    storage_uri="memory://",
)

class ProductSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    price = fields.Float(required=True, validate=validate.Range(min=0))


product_schema = ProductSchema()


class LoginSchema(Schema):
    username = fields.Str(required=True)
    password = fields.Str(required=True)


login_schema = LoginSchema()

USERS = {"admin": "admin123"}


def create_token(username):
    payload = {
        "sub": username,
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(minutes=30),
    }
    return jwt.encode(payload, app.config["SECRET_KEY"], algorithm="HS256")


def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify(error="missing or invalid Authorization header"), 401
        try:
            jwt.decode(
                header[len("Bearer "):],
                app.config["SECRET_KEY"],
                algorithms=["HS256"],
            )
        except jwt.PyJWTError:
            return jsonify(error="invalid or expired token"), 401
        return fn(*args, **kwargs)

    return wrapper




products = {1: {"id": 1, "name": "Laptop", "price": 1000.0}}
next_id = 2


@app.get("/healthz")
@limiter.exempt
def healthz():
    return jsonify(status="ok")


@app.post("/login")
@limiter.limit("5 per minute")  
def login():
    try:
        data = login_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify(errors=err.messages), 422
    expected = USERS.get(data["username"])
    if expected is None or not hmac.compare_digest(expected, data["password"]):
        return jsonify(error="wrong username or password"), 401
    return jsonify(token=create_token(data["username"]))


@app.get("/products")
@token_required
def list_products():
    return jsonify(list(products.values()))


@app.get("/products/<int:pid>")
@token_required
def get_product(pid):
    if pid not in products:
        return jsonify(error="not found"), 404
    return jsonify(products[pid])


@app.post("/products")
@token_required
def create_product():
    global next_id
    try:
        data = product_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify(errors=err.messages), 422
    item = {"id": next_id, **data}
    products[next_id] = item
    next_id += 1
    return jsonify(item), 201


@app.put("/products/<int:pid>")
@token_required
def update_product(pid):
    if pid not in products:
        return jsonify(error="not found"), 404
    try:
        data = product_schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify(errors=err.messages), 422
    products[pid] = {"id": pid, **data}
    return jsonify(products[pid])


@app.delete("/products/<int:pid>")
@token_required
def delete_product(pid):
    if products.pop(pid, None) is None:
        return jsonify(error="not found"), 404
    return "", 204


@app.errorhandler(429)
def too_many(e):
    return jsonify(error="rate limit exceeded", detail=str(e.description)), 429


if __name__ == "__main__":
    app.run()
