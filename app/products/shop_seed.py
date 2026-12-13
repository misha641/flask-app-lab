import json
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import click
from flask import current_app
from app.admin import Administrator
from app.extensions import db
from app.users.models import User
from .shop_models import Category, Product, Order, OrderItem

GROUPS = [
    (
        "phones",
        "Смартфони",
        "Nova OLED",
        [
            ("128 ГБ", 12499),
            ("256 ГБ", 14499),
            ("Pro 256 ГБ", 18999),
            ("Max 512 ГБ", 22999),
        ],
        "OLED 6,5″ · 5G · USB-C",
    ),
    (
        "laptops",
        "Ноутбуки",
        "AirBook",
        [
            ("13 / 256 ГБ", 23999),
            ("14 / 512 ГБ", 28999),
            ("15 / 512 ГБ", 31999),
            ("Pro / 1 ТБ", 42999),
        ],
        "IPS · Wi-Fi 6 · SSD",
    ),
    (
        "audio",
        "Навушники",
        "Pulse ANC",
        [("Lite", 1799), ("Studio", 2999), ("Pro", 3799), ("Max", 4999)],
        "Bluetooth · активне шумозаглушення · USB-C",
    ),
    (
        "monitors",
        "Монітори",
        "View IPS",
        [("24 FHD", 4999), ("27 QHD", 8999), ("27 UHD", 12499), ("32 UHD", 16999)],
        "IPS · HDMI · DisplayPort",
    ),
    (
        "accessories",
        "Аксесуари",
        "KeyLab",
        [("Compact", 1399), ("Wireless", 1899), ("TKL", 2199), ("Pro", 2899)],
        "Клавіатура · українська розкладка · регулювання нахилу",
    ),
]


@click.command("seed-shop")
def seed():
    categories = {}
    for slug, name, *_ in GROUPS + [("computers", "Комп’ютери")]:
        cat = db.session.scalar(db.select(Category).filter_by(name=name))
        if cat is None:
            cat = Category(name=name)
            db.session.add(cat)
        categories[slug] = cat
    for slug, name, line, variants, spec in GROUPS:
        for n, (variant, price) in enumerate(variants, 1):
            sku = f"{slug}-{n}"
            if not db.session.scalar(db.select(Product.id).filter_by(sku=sku)):
                db.session.add(
                    Product(
                        sku=sku,
                        name=f"{line} {variant}",
                        description=spec,
                        price=price,
                        stock=8 + n,
                        category=categories[slug],
                        image=f"/static/techora/{slug}.jpg",
                    )
                )
    path = Path(current_app.config["PRODUCTS_DB"])
    for row in (
        json.loads(path.read_text(encoding="utf-8"))["products"].values()
        if path.exists()
        else []
    ):
        sku = "tiny-" + str(row["id"])
        if db.session.scalar(db.select(Product.id).filter_by(sku=sku)):
            continue
        slug = row["category"]
        if slug not in categories:
            categories[slug] = db.session.scalar(
                db.select(Category).filter_by(name=slug)
            ) or Category(name=slug)
        image = (
            "/static/techora/"
            + (slug if slug in {"phones", "laptops", "computers"} else "accessories")
            + ".jpg"
        )
        if (
            row.get("image", "").startswith("uploads/")
            and (
                Path(current_app.config["PRODUCT_UPLOAD_DIR"]) / Path(row["image"]).name
            ).is_file()
        ):
            image = "/products/static/uploads/" + Path(row["image"]).name
        db.session.add(
            Product(
                sku=sku,
                name=row["name"],
                description=row["content"],
                price=Decimal(str(row["price"])),
                stock=row["quantity"],
                category=categories[slug],
                image=image,
                legacy_data=row,
            )
        )
    creds = Path(current_app.instance_path) / "techora-credentials.txt"
    passwords = []
    for username in ("techora_admin", "techora_buyer"):
        user = db.session.scalar(db.select(User).filter_by(username=username))
        if user is None:
            user = User(username=username, email=username + "@example.invalid")
            password = secrets.token_urlsafe(18)
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            passwords.append(f"{username}  {password}")
            if username == "techora_admin":
                db.session.add(Administrator(user_id=user.id))
        elif username == "techora_admin" and not db.session.get(Administrator, user.id):
            raise click.ClickException(
                "Ім’я адміністратора зайнято. Перевірте локальну БД."
            )
    # One-time demo orders, recorded at their original purchase prices.
    for i, status in enumerate(("Виконано", "Виконано", "Відправлено")):
        marker = f"techora-demo-{i}"
        if db.session.scalar(db.select(Order.id).filter_by(demo_key=marker)):
            continue
        product = db.session.scalar(db.select(Product).filter_by(sku=f"audio-{i+1}"))
        if product.stock < 1:
            raise click.ClickException(
                "Недостатній залишок для демонстраційного замовлення."
            )
        product.stock -= 1
        order = Order(
            user_id=user.id,
            status=status,
            demo_key=marker,
            created=datetime.now(timezone.utc) - timedelta(days=3 - i),
            customer={
                "name": "Демо",
                "email": "demo@localhost",
                "city": "Київ",
                "address": "Відділення 1",
                "delivery": "Нова пошта",
                "payment": "При отриманні",
            },
        )
        order.items.append(
            OrderItem(
                product=product, name=product.name, price=product.price, quantity=1
            )
        )
        db.session.add(order)
    db.session.commit()
    if passwords:
        with creds.open("a", encoding="utf-8") as file:
            file.write("\n".join(passwords) + "\n")
    click.echo(f"Каталог готовий. Локальні паролі: {creds}")
