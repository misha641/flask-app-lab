from flask import Blueprint, abort, jsonify, render_template, request, session
from app.extensions import db
from app.products.shop_models import Product

bp = Blueprint("cart", __name__, url_prefix="/cart")


def lines():
    contents = session.get("basket", {})
    products = db.session.scalars(
        db.select(Product).where(Product.id.in_(list(contents)))
    ).all()
    return [(p, contents[str(p.id)]) for p in products]


def state():
    rows = lines()
    return dict(
        count=sum(q for p, q in rows),
        total=str(sum(p.price * q for p, q in rows)),
        items=[
            dict(
                id=p.id,
                name=p.name,
                qty=q,
                stock=p.stock,
                price=str(p.price),
                subtotal=str(p.price * q),
            )
            for p, q in rows
        ],
    )


@bp.get("/")
def index():
    return render_template("shop/cart.html", cart=state())


@bp.post("/change")
def change():
    data = request.get_json()
    if not isinstance(data, dict) or data.get("action") not in ("set", "add", "clear"):
        abort(400)
    basket = dict(session.get("basket", {}))
    if data.get("action") == "clear":
        basket.clear()
    else:
        if type(data.get("id")) is not int or type(data.get("qty")) is not int:
            abort(400)
        product = db.get_or_404(Product, data["id"])
        key = str(product.id)
        qty = data["qty"]
        if data.get("action") == "add":
            qty += basket.get(key, 0)
        if qty < 0 or qty > product.stock:
            return jsonify(error="Перевірте доступний залишок."), 409
        if qty:
            basket[key] = qty
        else:
            basket.pop(key, None)
    session["basket"] = basket
    return jsonify(state())
