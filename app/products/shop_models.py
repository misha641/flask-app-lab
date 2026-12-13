from datetime import datetime, timezone
from app.extensions import db


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    def __str__(self):
        return self.name


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(100), unique=True, nullable=False)
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Numeric(12, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    image = db.Column(db.String(250), nullable=False)
    legacy_data = db.Column(db.JSON)
    category_id = db.Column(db.ForeignKey("category.id"), nullable=False)
    category = db.relationship(Category)
    __table_args__ = (
        db.CheckConstraint("price >= 0"),
        db.CheckConstraint("stock >= 0"),
    )

    def __str__(self):
        return self.name


class Wishlist(db.Model):
    user_id = db.Column(db.ForeignKey("users.id"), primary_key=True)
    product_id = db.Column(
        db.ForeignKey("product.id", ondelete="CASCADE"), primary_key=True
    )
    product = db.relationship(
        Product, backref=db.backref("favorites", cascade="all, delete-orphan")
    )


STATUSES = ("Нове", "Підтверджено", "В обробці", "Відправлено", "Виконано", "Скасовано")


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    demo_key = db.Column(db.String(50), unique=True)
    created = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    status = db.Column(db.String(32), default=STATUSES[0], nullable=False)
    customer = db.Column(db.JSON, nullable=False)
    items = db.relationship("OrderItem", cascade="all, delete-orphan")

    @property
    def total(self):
        return sum(i.price * i.quantity for i in self.items)


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.ForeignKey("product.id", ondelete="SET NULL"))
    product = db.relationship(Product, backref="sales")
    name = db.Column(db.String(150), nullable=False)
    price = db.Column(db.Numeric(12, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
