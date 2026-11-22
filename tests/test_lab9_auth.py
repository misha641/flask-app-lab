from unittest.mock import patch

from flask import render_template
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app import db
from app.users.models import User, load_user
from support import IsolatedAppTestCase


class Lab9AuthTests(IsolatedAppTestCase):
    def setUp(self):
        super().setUp()
        with self.app.app_context():
            db.create_all()

    def registration(self, **changes):
        return dict(username='student', email='student@example.com', password='Lab9-Test!2026',
                    confirm_password='Lab9-Test!2026', **changes)

    def register(self, **changes):
        return self.client.post('/users/register', data=self.registration(**changes))

    def login(self, password='Lab9-Test!2026'):
        return self.client.post('/users/login', data={'username':'student','password':password})

    def test_login_and_register_pages_and_guest_menu(self):
        for path in ('/users/login','/users/register'):
            response=self.client.get(path)
            self.assertEqual(response.status_code,200)
            self.assertIn('name="csrf_token"',response.text)
            self.assertIn('href="/users/register"',response.text)
            self.assertNotIn('href="/account"',response.text)

    def test_registration_persists_bcrypt_hash_and_checks_password(self):
        response=self.register()
        self.assertEqual(response.status_code,302)
        self.assertEqual(response.location,'/users/login')
        with self.app.app_context():
            user=db.session.scalar(select(User))
            self.assertEqual(user.username,'student')
            self.assertEqual(user.email,'student@example.com')
            self.assertTrue(user.password.startswith('$2b$'))
            self.assertNotEqual(user.password,'Lab9-Test!2026')
            self.assertTrue(user.check_password('Lab9-Test!2026'))
            self.assertFalse(user.check_password('wrong-password'))

    def test_duplicate_username_and_email_separately(self):
        self.register()
        for changes,message in [({'username':'STUDENT','email':'other@example.com'},'ім’я користувача вже'),
                                ({'username':'other','email':'STUDENT@example.com'},'адреса email вже')]:
            data=self.registration()
            data.update(changes)
            response=self.client.post('/users/register',data=data)
            self.assertEqual(response.status_code,200)
            self.assertIn(message,response.text)
        with self.app.app_context():
            self.assertEqual(len(db.session.scalars(select(User)).all()),1)

    def test_invalid_fields_do_not_create_users(self):
        for change in ({'username':'a'},{'username':'bad name'},{'email':'invalid'},
                       {'password':'short'},{'confirm_password':'mismatch'},
                       {'password':'я'*40,'confirm_password':'я'*40}):
            data=self.registration()
            data.update(change)
            response=self.client.post('/users/register',data=data)
            self.assertEqual(response.status_code,200)
            self.assertIn('is-invalid',response.text)
        with self.app.app_context():
            self.assertEqual(db.session.scalars(select(User)).all(),[])

    def test_login_account_user_list_and_logout(self):
        self.register()
        response=self.login()
        self.assertEqual(response.location,'/account')
        account=self.client.get('/account')
        self.assertEqual(account.status_code,200)
        self.assertIn('student@example.com',account.text)
        self.assertIn('<strong>student</strong>',account.text)
        self.assertIn('Вихід',account.text)
        self.assertNotIn('href="/users/register"',account.text)
        with self.client.session_transaction() as session:
            self.assertIn('_user_id',session)
            self.assertNotIn('password',session)
            self.assertNotIn('username',session)
        listing=self.client.get('/users/list')
        self.assertEqual(listing.status_code,200)
        self.assertIn('student@example.com',listing.text)
        self.assertIn('<strong>1</strong>',listing.text)
        self.assertNotIn('$2b$',listing.text)
        self.assertEqual(self.client.get('/users/register').location,'/account')
        self.assertEqual(self.client.post('/users/logout').location,'/users/login')
        self.assertEqual(self.client.get('/account').status_code,302)

    def test_wrong_password_does_not_authenticate(self):
        self.register()
        response=self.login('incorrect')
        self.assertEqual(response.location,'/users/login')
        with self.client.session_transaction() as session:
            self.assertNotIn('_user_id',session)

    def test_guest_is_redirected_from_each_protected_page(self):
        for path in ('/account','/users/profile','/users','/users/list'):
            response=self.client.get(path)
            self.assertEqual(response.status_code,302)
            self.assertTrue(response.location.startswith('/users/login'))

    def test_werkzeug_scrypt_and_pbkdf2_login_compatibility(self):
        for method in ('scrypt','pbkdf2:sha256'):
            with self.app.app_context():
                user=db.session.scalar(select(User).where(User.username=='student'))
                if user is None:
                    user=User(username='student',email='student@example.com')
                    db.session.add(user)
                user.password=generate_password_hash('Lab9-Test!2026',method=method)
                old_hash=user.password
                db.session.commit()
            self.assertEqual(self.login().location,'/account')
            with self.app.app_context():
                self.assertEqual(db.session.scalar(select(User)).password,old_hash)
            self.client.post('/users/logout')

    def test_empty_list_template_message(self):
        with self.app.test_request_context():
            page=render_template('users/list.html',title='Користувачі',users=[],user_count=0)
            self.assertIn('Зареєстрованих користувачів поки немає.',page)
            self.assertIn('<strong>0</strong>',page)

    def test_csrf_protects_register_login_and_logout(self):
        for path in ('/users/register','/users/login','/users/logout'):
            self.assertEqual(self.client.post(path,data=self.registration(),csrf=False).status_code,400)

    def test_invalid_and_missing_user_ids_fail_closed(self):
        with self.app.app_context():
            for value in ('bad','-1','999999','9'*100,None):
                self.assertIsNone(load_user(value))

    def test_no_open_redirect_via_next(self):
        self.register()
        response=self.client.post('/users/login?next=https://example.com',data={'username':'student','password':'Lab9-Test!2026'})
        self.assertEqual(response.location,'/account')

    def test_registration_integrity_error_rolls_back(self):
        with patch.object(db.session,'commit',side_effect=IntegrityError('insert',{},Exception('duplicate'))):
            response=self.register()
        self.assertEqual(response.status_code,200)
        self.assertIn('уже існує',response.text)
        self.assertEqual(self.register().status_code,302)

    def test_invalid_hash_or_overlong_password_is_rejected(self):
        with self.app.app_context():
            user=User(username='x',email='x@example.com',password='$2b$invalid')
            self.assertFalse(user.check_password('test'))
            user.set_password('Lab9-Test!2026')
            self.assertFalse(user.check_password('x'*73))
            with self.assertRaises(ValueError):
                user.set_password('я'*40)
