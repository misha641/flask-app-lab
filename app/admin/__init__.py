from pathlib import Path
from uuid import uuid4
from flask import Blueprint, abort, current_app, redirect, render_template, url_for
from flask_babel import Babel
from flask_admin import Admin, AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from flask_admin.form import BaseForm
from flask_login import current_user
from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from PIL import Image, ImageOps
from wtforms import SelectField
from wtforms.validators import NumberRange
from app.extensions import db
from app.orders import notify
from app.products.shop import clean_description
from app.products.shop_models import Category, Product, Order, STATUSES
from app.users.models import User

bp = Blueprint("management", __name__, url_prefix="/management")


class Administrator(db.Model):
    user_id = db.Column(db.ForeignKey("users.id"), primary_key=True)


def authorized():
    return (
        current_user.is_authenticated
        and db.session.get(Administrator, current_user.id) is not None
    )


class Restricted:
    def is_accessible(self):
        return authorized()

    def inaccessible_callback(self, name, **kwargs):
        abort(403)


class Dashboard(Restricted, AdminIndexView):
    @expose("/")
    def index(self):
        return redirect(url_for("management.stats"))


class AdminForm(FlaskForm, BaseForm):
    """Flask-WTF CSRF with the edited object required by Flask-Admin validators."""


class Manager(Restricted, ModelView):
    form_base_class = AdminForm
    column_labels = dict(
        name="Назва",
        sku="Артикул",
        category="Категорія",
        price="Ціна, ₴",
        stock="Залишок",
        description="Опис",
        status="Статус",
        total="Сума, ₴",
        created="Дата",
        user_id="Покупець",
        username="Ім’я користувача",
        email="Email",
    )


class ProductAdmin(Manager):
    form_columns = ("sku", "name", "category", "price", "stock", "description", "photo")
    form_extra_fields = {"photo": FileField("Фотографія (JPEG, PNG, WebP)")}
    form_args = {
        "price": {"validators": [NumberRange(min=0)]},
        "stock": {"validators": [NumberRange(min=0)]},
    }
    column_list = ("sku", "name", "category", "price", "stock")
    extra_css = ["/static/techora/quill.snow.css"]
    extra_js = ["/static/techora/quill.js", "/static/techora/editor.js"]

    def on_model_change(self, form, model, is_created):
        model.description = clean_description(model.description)
        photo = form.photo.data
        if photo and photo.filename:
            with Image.open(photo.stream) as src:
                if (
                    src.format not in ("JPEG", "PNG", "WEBP")
                    or src.width * src.height > 20000000
                ):
                    raise ValueError("Неприпустимий формат або розмір фотографії.")
                image = ImageOps.exif_transpose(src).convert("RGB")
                image.thumbnail((1200, 1200))
                directory = Path(current_app.config["PRODUCT_UPLOAD_DIR"])
                directory.mkdir(parents=True, exist_ok=True)
                name = uuid4().hex + ".jpg"
                image.save(directory / name, "JPEG", quality=85)
                model.image = "/products/static/uploads/" + name
        if not model.image:
            raise ValueError("Додайте фотографію товару.")


class CategoryAdmin(Manager):
    form_columns = ("name",)


class OrdersAdmin(Manager):
    can_create = False
    can_delete = False
    form_columns = ("status",)
    form_overrides = {"status": SelectField}
    form_args = {"status": {"choices": [(s, s) for s in STATUSES]}}
    column_list = ("id", "user_id", "created", "status", "total")

    def after_model_change(self, form, model, is_created):
        notify(model)


class UserAdmin(Manager):
    can_create = can_edit = can_delete = False
    column_list = ("id", "username", "email")


def setup(app):
    Babel(app, default_locale="uk")
    admin = Admin(app, name="TECHORA", index_view=Dashboard(url="/admin"))
    for view, model, name in [
        (ProductAdmin, Product, "Товари"),
        (CategoryAdmin, Category, "Категорії"),
        (OrdersAdmin, Order, "Замовлення"),
        (UserAdmin, User, "Користувачі"),
    ]:
        admin.add_view(view(model, db, name=name))


@bp.before_request
def check_access():
    if not authorized():
        abort(403)


@bp.get("/stats")
def stats():
    orders = db.session.scalars(db.select(Order).order_by(Order.created)).all()
    days = {}
    popular = {}
    statuses = {s: 0 for s in STATUSES}
    for order in orders:
        statuses[order.status] += 1
        if order.status == "Виконано":
            day = order.created.date().isoformat()
            days[day] = days.get(day, 0) + float(order.total)
        if order.status != "Скасовано":
            for item in order.items:
                popular[item.name] = popular.get(item.name, 0) + item.quantity
    return render_template(
        "shop/stats.html",
        days=days,
        statuses=statuses,
        count=len(orders),
        revenue=sum(days.values()),
        popular=sorted(popular.items(), key=lambda pair: -pair[1])[:5],
    )


@bp.get("/mail")
def inbox():
    folder = Path(
        current_app.config.get("MAIL_PREVIEW_DIR")
        or Path(current_app.instance_path) / "mail-preview"
    )
    return render_template(
        "shop/mail.html",
        messages=[p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.txt"))],
    )
