from flask import Flask, jsonify, request

app = Flask(__name__)

products = [{"id": 1, "name": "Laptop", "price": 1000}]


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.get("/products")
def list_products():
    return jsonify(products)


@app.post("/products")
def create_product():
    data = request.get_json(silent=True) or {}
    if "name" not in data or "price" not in data:
        return jsonify(error="name and price are required"), 400
    item = {"id": len(products) + 1, "name": data["name"], "price": data["price"]}
    products.append(item)
    return jsonify(item), 201


if __name__ == "__main__":
    app.run()
