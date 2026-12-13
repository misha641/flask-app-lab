# TECHORA · відеозахист

## Запуск у Windows PowerShell

Для підготовленого проєкту виконайте дві команди.

```powershell
Set-Location 'D:\UNIVERSYTY\WebPython\flask_app_Venhrynovych'
.\.venv\Scripts\python.exe -m flask --app run run --port 8080 --no-debugger --no-reload
```

Відкрийте **http://127.0.0.1:8080/**. Перед записом скопіюйте паролі з локального `instance/techora-credentials.txt`. Для покупця використайте **techora_buyer**, для адміністратора — **techora_admin**. Зручно увійти у двох окремих профілях браузера.

Для чистої копії створіть середовище командою `py -m venv .venv`, виконайте `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, скопіюйте `.env.example` у `.env` і задайте власне випадкове значення `SECRET_KEY`. Потім виконайте з кореня проєкту:

```powershell
.\.venv\Scripts\python.exe -m flask --app run db upgrade
.\.venv\Scripts\python.exe -m flask --app run seed-shop
```

Команда заповнення створює облікові записи, записує нові паролі в локальний файл, імпортує товари з `data/products.json` за початковим ідентифікатором та додає замовлення для графіків.

## Сценарій на 4 хв 50 с

| Час | У браузері | У VS Code |
|---|---|---|
| 0:00–0:40 | Покажіть головну, виберіть навушники, знайдіть Pulse. Змініть межі ціни, порядок і сторінку повного каталогу. | `app/products/shop.py` — `shop_home` і `catalog` |
| 0:40–1:30 | Як покупець відкрийте картку, змініть обране, додайте товар у кошик. Змініть кількість і покажіть нову суму. | `app/cart/__init__.py` і `app/static/techora/shop.js` |
| 1:30–2:25 | Заповніть контакти, виберіть доставку й оплату при отриманні. Відкрийте історію та PDF. | `app/orders/__init__.py` — `checkout`. У `app/products/shop_models.py` відкрийте `OrderItem`. |
| 2:25–3:30 | В окремому вікні адміністратора відкрийте товар, покажіть редактор і поле фото. Змініть статус нового замовлення. | `app/admin/__init__.py` — `ProductAdmin` і `OrdersAdmin` |
| 3:30–4:10 | Покажіть графіки, дохід, популярні товари й два листи з номером замовлення. | `app/templates/shop/stats.html`, функція `notify` в модулі замовлень |
| 4:10–4:50 | Оновіть історію покупця, покажіть новий статус і мобільну головну. | Останні рядки `docs/final-project/tests.txt` |

## Адреси сторінок

Додавайте шлях до **http://127.0.0.1:8080**.

| Сторінка | Шлях |
|---|---|
| Головна, каталог, приклад пошуку, товар | `/`, `/shop/catalog`, `/shop/catalog?q=Pulse&sort=cheap`, `/shop/p/1` |
| Обране, кошик, оформлення | `/shop/wishlist`, `/cart/`, `/orders/checkout` |
| Реєстрація, вхід, профіль | `/users/register`, `/users/login`, `/account` |
| Історія, приклад квитанції покупця у локальній БД | `/orders/`, `/orders/4/receipt` |
| Адмінпанель, статистика | `/admin/`, `/management/stats` |
| Товари, категорії, замовлення, користувачі | `/admin/product/`, `/admin/category/`, `/admin/order/`, `/admin/user/` |
| Листи адміністратора | `/management/mail` |
| Попередні лабораторні, каталог TinyDB | `/labs/`, `/products/` |

## Архітектура та бібліотеки

Фабрика застосунку — `app/__init__.py:11`. Наявний Blueprint **products** обслуговує каталог та обране, **users** — авторизацію. Нові Blueprints — **cart**, **orders**, **management**. Flask-Admin реєструє представлення під `/admin/`.

| Технологія | Призначення | Файл і рядок |
|---|---|---|
| Flask-SQLAlchemy, SQLAlchemy | Зв’язки, грошова ціна Numeric, транзакція покупки | `app/__init__.py:33`, `app/products/shop_models.py:62`, `app/orders/__init__.py:72` |
| Flask-Migrate, Alembic | Створення схеми поверх lab9 | `app/__init__.py:34`, `migrations/versions/24044d2d3d38_techora_catalog_orders_wishlist_and_.py:19` |
| Flask-Login, Flask-Bcrypt | Сесія й перевірка пароля | `app/__init__.py:30`, `app/__init__.py:31`, `app/users/models.py:20` |
| Flask-WTF, WTForms, email-validator | CSRF і перевірка полів оформлення | `app/__init__.py:32`, `app/orders/__init__.py:28` |
| Flask-Admin, Flask-Babel | Панель керування й українська локалізація | `app/admin/__init__.py:123` |
| Pillow, bleach | Перевірка формату, зменшення фото й очищення HTML | `app/admin/__init__.py:85`, `app/products/shop.py:11` |
| Quill | Редактор опису товару | `app/static/techora/editor.js:1` |
| Chart.js | Графіки доходу й статусів | `app/admin/__init__.py:142`, `app/templates/shop/stats.html:1` |
| Flask-Mail | Повідомлення про оформлення та зміну статусу | `app/__init__.py:53`, `app/orders/__init__.py:46` |
| ReportLab | PDF-квитанція зі шрифтом для українських символів | `app/orders/__init__.py:133` |
| Fetch API | JSON і перерахунок кошика | `app/static/techora/shop.js:1`, `app/cart/__init__.py:41` |
| TinyDB | Джерело старих товарів. Імпорт зберігає початкові поля в legacy_data | `app/products/shop_seed.py:63` |

## Дані й перевірки

- 23 товари — 20 демонстраційних конфігурацій і 3 записи TinyDB. Варіанти однієї лінійки мають спільну ілюстративну фотографію категорії з Unsplash. Всі 23 зображення перевірено у браузері на трьох сторінках каталогу.
- Ревізія SQLite — `24044d2d3d38`. Перевірка зовнішніх ключів повернула порожній список порушень. Під час повторного заповнення записи, паролі й залишки збереглися. Початкові копії SQLite і TinyDB лежать у `instance/before-techora-20261213-122828/`.
- У Playwright з Microsoft Edge перевірено пошук, ціну, сортування, категорію, пагінацію, обране, зміну кількості, видалення й очищення кошика. Оформлено покупку №4, перевірено історію, PDF, зміну статусу на «Підтверджено», графіки, два сповіщення й головну при ширині 390 px.
- Пошта працює в режимі локального перегляду. Як адміністратор відкрийте **http://127.0.0.1:8080/management/mail**. Якщо встановлено Mailpit, для SMTP задайте `TECHORA_SMTP=1`, `MAIL_SERVER=127.0.0.1`, `MAIL_PORT=1025` у `.env`, перезапустіть Flask та відкрийте **http://127.0.0.1:8025/**. Єдиний одержувач — `demo@localhost`.
- Повний прогін — [tests.txt](tests.txt). Перевірено права доступу, відкат усієї покупки при нестачі залишку, збереження історії після видалення товару, редагування товару без повторного завантаження фото, обробку фото та очищення HTML.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
```

