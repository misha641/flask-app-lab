from decimal import Decimal, InvalidOperation
import bleach
from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from app.extensions import db
from . import products_bp
from .shop_models import Product, Category, Wishlist, Order, OrderItem


@products_bp.app_template_filter("rich_description")
def clean_description(value):
    return bleach.clean(
        value or "",
        tags=["p", "b", "strong", "i", "em", "ul", "ol", "li", "br"],
        attributes={},
        strip=True,
    )


@products_bp.get("/shop/")
def shop_home():
    sales = (
        db.select(OrderItem.product_id, db.func.sum(OrderItem.quantity).label("units"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.status != "Скасовано")
        .group_by(OrderItem.product_id)
        .subquery()
    )
    products = db.session.scalars(
        db.select(Product)
        .outerjoin(sales, Product.id == sales.c.product_id)
        .where(Product.stock > 0)
        .order_by(db.func.coalesce(sales.c.units, 0).desc(), Product.id)
        .limit(8)
    ).all()
    return render_template(
        "shop/home.html",
        products=products,
        categories=db.session.scalars(db.select(Category)).all(),
    )


@products_bp.get("/shop/catalog")
def catalog():
    stmt = db.select(Product)
    q = request.args.get("q", "").strip()
    if q:
        stmt = stmt.where(Product.name.icontains(q, autoescape=True))
    category = request.args.get("category", type=int)
    if category:
        stmt = stmt.where(Product.category_id == category)
    for key in ("min", "max"):
        raw = request.args.get(key)
        if raw:
            try:
                value = Decimal(raw)
                if not value.is_finite() or not 0 <= value <= 9999999999:
                    raise ValueError
            except (InvalidOperation, ValueError):
                abort(400)
            stmt = stmt.where(
                Product.price >= value if key == "min" else Product.price <= value
            )
    sort = {
        "cheap": Product.price.asc(),
        "expensive": Product.price.desc(),
        "az": Product.name.asc(),
        "za": Product.name.desc(),
    }
    page = db.paginate(
        stmt.order_by(sort.get(request.args.get("sort"), Product.id), Product.id),
        per_page=8,
    )
    return render_template(
        "shop/catalog.html",
        page=page,
        categories=db.session.scalars(db.select(Category)).all(),
    )


@products_bp.get("/shop/p/<int:id>")
def shop_product(id):
    return render_template("shop/product.html", p=db.get_or_404(Product, id))


@products_bp.post("/shop/wishlist/<int:id>")
@login_required
def favorite(id):
    db.get_or_404(Product, id)
    row = db.session.get(Wishlist, (current_user.id, id))
    if row:
        db.session.delete(row)
    else:
        db.session.add(Wishlist(user_id=current_user.id, product_id=id))
    db.session.commit()
    return redirect(url_for("products.wishlist"))


@products_bp.get("/shop/wishlist")
@login_required
def wishlist():
    products = db.session.scalars(
        db.select(Product).join(Wishlist).where(Wishlist.user_id == current_user.id)
    ).all()
    return render_template("shop/wishlist.html", products=products)
