import random
import time

from flask import Flask, jsonify
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)


metrics = PrometheusMetrics(app)
metrics.info("app_info", "Thong tin ung dung", version="1.0.0")

products = [{"id": 1, "name": "Laptop", "price": 1000.0}]


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.get("/products")
def list_products():
    return jsonify(products)


@app.get("/slow")
def slow():
    
    time.sleep(random.uniform(0.1, 1.0))
    return jsonify(status="slow but ok")


@app.get("/error")
def error():
    
    return jsonify(error="simulated failure"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
