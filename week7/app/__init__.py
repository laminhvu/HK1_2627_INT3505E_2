
from flask import Flask
from flask_smorest import Api

from .api.health import health_bp
from .api.products import products_bp
from .api.orders import orders_bp
from .errors import register_error_handlers
from .extensions import db


def create_app(config=None):
    app = Flask(__name__)

    app.config.update(
        SQLALCHEMY_DATABASE_URI="sqlite:///products.db",

        API_TITLE="Product Order API",
        API_VERSION="v1",
        OPENAPI_VERSION="3.0.3",

        OPENAPI_URL_PREFIX="/",
        OPENAPI_JSON_PATH="openapi.json",
        OPENAPI_SWAGGER_UI_PATH="/docs",
        OPENAPI_SWAGGER_UI_URL=(
            "https://cdn.jsdelivr.net/npm/swagger-ui-dist/"
        ),
    )

    if config:
        app.config.update(config)

    db.init_app(app)


    app.register_blueprint(health_bp)

 
    api = Api(app)
    api.register_blueprint(products_bp)
    api.register_blueprint(orders_bp)

    register_error_handlers(app)

    with app.app_context():
        from . import models
        db.create_all()

    return app
