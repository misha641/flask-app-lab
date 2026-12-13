from io import BytesIO
from pathlib import Path
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    send_file,
    session,
    url_for,
)
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from wtforms import StringField, SelectField
from wtforms.validators import DataRequired, Email, Length, Regexp
from flask_mail import Mail, Message
from sqlalchemy import update
from app.extensions import db
from app.products.shop_models import Product, Order, OrderItem
from app.cart import lines

bp = Blueprint("orders", __name__, url_prefix="/orders")
mail = Mail()


class Checkout(FlaskForm):
    name = StringField("Ім’я", validators=[DataRequired(), Length(max=100)])
    phone = StringField(
        "Телефон",
        validators=[
            DataRequired(),
            Regexp(r"^(?=(?:\D*\d){9,15}\D*$)\+?[\d ()-]{9,20}$"),
        ],
    )
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    city = StringField("Місто", validators=[DataRequired(), Length(max=100)])
    address = StringField(
        "Адреса або відділення", validators=[DataRequired(), Length(max=200)]
    )
    delivery = SelectField("Доставка", choices=["Нова пошта", "Кур’єр"])
    payment = SelectField("Оплата", choices=["При отриманні"])


def notify(order):
    body = (
        f"Замовлення №{order.id}. Статус: {order.status}. Сума: {order.total:.2f} грн."
    )
    msg = Message(
        f"TECHORA · Замовлення №{order.id}", recipients=["demo@localhost"], body=body
    )
    folder = Path(
        current_app.config.get("MAIL_PREVIEW_DIR")
        or Path(current_app.instance_path) / "mail-preview"
    )
    folder.mkdir(exist_ok=True)
    with (folder / f"{order.id}.txt").open("a", encoding="utf-8") as file:
        file.write(f"Кому: {msg.recipients[0]}\nТема: {msg.subject}\n{msg.body}\n\n")
    if (
        current_app.config["MAIL_SERVER"] in ("localhost", "127.0.0.1")
        and current_app.config["TECHORA_SMTP"]
    ):
        try:
            mail.send(msg)
        except OSError:
            current_app.logger.warning("Лист доступний у локальному перегляді.")


@bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    rows = lines()
    if len(rows) != len(session.get("basket", {})):
        session["basket"] = {str(product.id): qty for product, qty in rows}
        flash("Деякі товари більше недоступні. Перегляньте оновлений кошик.")
        return redirect(url_for("cart.index"))
    if not rows:
        flash("Кошик порожній.")
        return redirect(url_for("cart.index"))
    form = Checkout()
    if form.validate_on_submit():
        order = Order(
            user_id=current_user.id,
            customer={f.name: f.data for f in form if f.name != "csrf_token"},
        )
        for product, qty in rows:
            result = db.session.execute(
                update(Product)
                .where(
                    Product.id == product.id,
                    Product.stock >= qty,
                    Product.price == product.price,
                )
                .values(stock=Product.stock - qty)
            )
            if result.rowcount != 1:
                db.session.rollback()
                flash("Змінилися ціна або залишок. Перевірте кошик.")
                return redirect(url_for("cart.index"))
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    name=product.name,
                    price=product.price,
                    quantity=qty,
                )
            )
        db.session.add(order)
        db.session.commit()
        session.pop("basket", None)
        notify(order)
        flash(f"Замовлення №{order.id} оформлено.")
        return redirect(url_for("orders.history"))
    return render_template(
        "shop/checkout.html", form=form, total=sum(p.price * q for p, q in rows)
    )


@bp.get("/")
@login_required
def history():
    orders = db.session.scalars(
        db.select(Order)
        .where(Order.user_id == current_user.id)
        .order_by(Order.id.desc())
    ).all()
    return render_template("shop/history.html", orders=orders)


@bp.get("/<int:id>/receipt")
@login_required
def receipt(id):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import reportlab

    order = db.get_or_404(Order, id)
    if order.user_id != current_user.id:
        abort(403)
    font = next(
        p
        for p in (
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path(reportlab.__file__).parent / "fonts/Vera.ttf",
        )
        if p.exists()
    )
    pdfmetrics.registerFont(TTFont("Receipt", str(font)))
    buf = BytesIO()
    pdf = Canvas(buf)
    y = 790
    for line in [
        f"TECHORA · Квитанція №{id}",
        *[
            f"{i.name} × {i.quantity} — {i.price*i.quantity:.2f} грн"
            for i in order.items
        ],
        f"Разом: {order.total:.2f} грн",
    ]:
        pdf.setFont("Receipt", 12)
        pdf.drawString(42, y, line)
        y -= 25
        if y < 45:
            pdf.showPage()
            y = 790
    pdf.save()
    buf.seek(0)
    return send_file(buf, mimetype="application/pdf", download_name=f"techora-{id}.pdf")
