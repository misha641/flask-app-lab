import tempfile
import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.products.shop_models import Category, Product, Order, OrderItem
from app.users.models import User


class ShopTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = create_app(
            "testing", {"WTF_CSRF_ENABLED": False, "MAIL_PREVIEW_DIR": temp.name}
        )
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        db.create_all()
        self.addCleanup(db.session.remove)
        category = Category(name="Аудіо")
        self.products = [
            Product(
                name=name,
                sku=name,
                price=Decimal("29.95"),
                stock=2,
                category=category,
                image="/static/techora/audio.jpg",
            )
            for name in ("Alpha", "Beta")
        ]
        self.buyer = User(username="buyer", email="buyer@example.com")
        self.buyer.set_password("local-test-password")
        db.session.add_all([self.buyer, *self.products])
        db.session.commit()
        self.client = self.app.test_client()
        self.form = dict(
            name="Анна",
            phone="+380671234567",
            email="demo@example.com",
            city="Київ",
            address="Відділення 1",
            delivery="Нова пошта",
            payment="При отриманні",
        )

    def login(self):
        self.client.post(
            "/users/login",
            data={"username": "buyer", "password": "local-test-password"},
        )

    def add(self, p, qty=1):
        return self.client.post(
            "/cart/change", json={"action": "add", "id": p.id, "qty": qty, "price": 0}
        )

    def test_purchase_keeps_snapshot(self):
        product = self.products[0]
        self.assertEqual(self.add(product, 2).json["total"], "59.90")
        self.login()
        self.assertEqual(
            self.client.post("/orders/checkout", data=self.form).location, "/orders/"
        )
        item = db.session.scalar(db.select(OrderItem))
        self.assertEqual(item.price, Decimal("29.95"))
        self.assertEqual(product.stock, 0)
        db.session.delete(product)
        db.session.commit()
        self.assertIsNone(item.product_id)
        self.assertEqual(item.name, "Alpha")
        self.assertEqual(db.session.scalar(db.select(Order)).total, Decimal("59.90"))
        self.assertEqual(
            self.client.get("/orders/1/receipt").mimetype, "application/pdf"
        )

    def test_shortage_rolls_back_entire_purchase(self):
        self.login()
        for product in self.products:
            self.add(product, 2)
        self.products[1].stock = 1
        db.session.commit()
        self.assertEqual(
            self.client.post("/orders/checkout", data=self.form).location, "/cart/"
        )
        self.assertEqual(self.products[0].stock, 2)
        self.assertIsNone(db.session.scalar(db.select(Order)))

    def test_access_and_cart_validation(self):
        product = self.products[0]
        self.assertEqual(self.add(product, 3).status_code, 409)
        self.assertEqual(self.add(product, -3).status_code, 409)
        self.assertEqual(self.client.get("/admin/").status_code, 403)
        self.login()
        self.assertEqual(self.client.get("/management/mail").status_code, 403)
        other = User(username="other", email="other@example.com", password="unused")
        db.session.add(other)
        db.session.flush()
        order = Order(user_id=other.id, customer={})
        db.session.add(order)
        db.session.commit()
        self.assertEqual(
            self.client.get(f"/orders/{order.id}/receipt").status_code, 403
        )
        self.assertNotIn(
            f"№{order.id}", self.client.get("/orders/").get_data(as_text=True)
        )

    def test_admin_product_lifecycle(self):
        from io import BytesIO
        from pathlib import Path
        from PIL import Image
        from app.admin import Administrator

        self.login()
        db.session.add(Administrator(user_id=self.buyer.id))
        db.session.commit()
        with tempfile.TemporaryDirectory() as directory:
            self.app.config["PRODUCT_UPLOAD_DIR"] = directory
            picture = BytesIO()
            Image.new("RGB", (1400, 700)).save(picture, format="PNG")
            picture.seek(0)
            form = dict(
                sku="review",
                name="Review",
                category=str(self.products[0].category_id),
                price="19.99",
                stock="5",
                description="<p>Товар</p><iframe></iframe>",
            )
            response = self.client.post(
                "/admin/product/new/", data={**form, "photo": (picture, "review.png")}
            )
            self.assertEqual(response.status_code, 302)
            product = db.session.scalar(db.select(Product).filter_by(sku="review"))
            self.assertEqual(product.description, "<p>Товар</p>")
            with Image.open(Path(directory) / Path(product.image).name) as image:
                self.assertEqual((image.format, image.size), ("JPEG", (1200, 600)))
            form["stock"] = "8"
            self.assertEqual(
                self.client.post(
                    f"/admin/product/edit/?id={product.id}", data=form
                ).status_code,
                302,
            )
            self.assertEqual(product.stock, 8)
            product_id = product.id
            self.client.post("/admin/product/delete/", data={"id": str(product_id)})
            self.assertIsNone(db.session.get(Product, product_id))
