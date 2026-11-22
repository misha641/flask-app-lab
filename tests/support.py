import re
import tempfile
import unittest
from pathlib import Path

from flask.testing import FlaskClient

from app import create_app, db


class CSRFClient(FlaskClient):
    def post(self, *args, csrf=True, **kwargs):
        # Отримуємо справжній токен через GET, як браузер. Захист не вимикається.
        if csrf:
            page = self.get('/users/login', follow_redirects=True).get_data(as_text=True)
            token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
            data = dict(kwargs.get('data') or {})
            data.setdefault('csrf_token', token)
            kwargs['data'] = data
        response = super().post(*args, **kwargs)
        # Закриваємо також тимчасовий multipart-потік великих завантажень.
        response.get_data()
        response.close()
        response.request.input_stream.close()
        return response


class IsolatedAppTestCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.app = create_app('testing', {
            'PRODUCTS_DB': self.directory / 'data' / 'products.json',
            'CONTACT_LOG': self.directory / 'logs' / 'contacts.log',
            'PRODUCT_UPLOAD_DIR': self.directory / 'uploads',
        })
        self.addCleanup(self.close_database)
        self.app.test_client_class = CSRFClient
        self.client = self.app.test_client()

    def seed_login_user(self):
        from app.users.models import User
        with self.app.app_context():
            db.create_all()
            user = User(username='misha', email='misha@example.com')
            user.set_password('lab4pass')
            db.session.add(user)
            db.session.commit()

    def close_database(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
