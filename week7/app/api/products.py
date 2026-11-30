
from flask import abort
from flask_smorest import Blueprint
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import Product
from ..errors import Conflict

from ..schemas.product import (
    ProductOut,
    ProductIn,
    ProductPatch,
    ReserveIn,
 
)


products_bp = Blueprint(
    "products",
    __name__,
    url_prefix="/api/v1/products",
    description="Product management API",
)


@products_bp.route("", methods=["GET"])

@products_bp.response(200)
def list_products(args):
    page = args["page"]
    size = args["size"]

    base = db.select(Product).where(Product.archived.is_(False))

    rows = db.session.execute(
        base.order_by(Product.id)
        .offset((page - 1) * size)
        .limit(size)
    ).scalars().all()

    total = db.session.scalar(
        db.select(db.func.count())
        .select_from(Product)
        .where(Product.archived.is_(False))
    )

    return {
        "items": rows,
        "page": page,
        "size": size,
        "total": total,
    }


@products_bp.route("", methods=["POST"])
@products_bp.arguments(ProductIn)
@products_bp.response(201, ProductOut)
def create_product(body):
    p = Product(**body)
    db.session.add(p)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise Conflict("sku already exists")

    return p


@products_bp.route("/<int:id>", methods=["PATCH"])
@products_bp.arguments(ProductPatch(partial=True))
@products_bp.response(200, ProductOut)
def patch_product(body, id):
    p = db.get_or_404(Product, id)

    if p.archived:
        abort(404)

    for key, value in body.items():
        setattr(p, key, value)

    db.session.commit()
    return p


@products_bp.route("/<int:id>", methods=["DELETE"])
@products_bp.response(204)
def delete_product(id):
    p = db.get_or_404(Product, id)

    if p.archived:
        abort(404)

    p.archived = True
    db.session.commit()

    return None


@products_bp.route("/<int:id>", methods=["GET"])
@products_bp.response(200, ProductOut)
def get_product(id):
    p = db.get_or_404(Product, id)

    if p.archived:
        abort(404)

    return p


@products_bp.route("/<int:id>/reserve", methods=["POST"])
@products_bp.arguments(ReserveIn)
@products_bp.response(200, ProductOut)
def reserve_product(body, id):
    qty = body["qty"]

    p = db.get_or_404(Product, id)

    if p.archived:
        abort(404)

    result = db.session.execute(
        update(Product)
        .where(
            Product.id == id,
            Product.archived.is_(False),
            Product.qty_in_stock >= qty,
        )
        .values(qty_in_stock=Product.qty_in_stock - qty)
    )

    if result.rowcount == 0:
        db.session.rollback()
        raise Conflict("insufficient stock")

    db.session.commit()
    db.session.refresh(p)

    return p
