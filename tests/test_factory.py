import unittest
from unittest.mock import patch

from sqlalchemy import inspect, text

from app import create_app, db
from support import IsolatedAppTestCase


class FactoryTests(IsolatedAppTestCase):
    def test_development_and_testing_are_independent(self):
        development = create_app('development', {'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
        self.assertTrue(development.debug)
        self.assertFalse(development.testing)
        self.assertTrue(self.app.testing)
        self.assertFalse(self.app.debug)
        self.assertIsNot(development, self.app)
        development.config['MARKER'] = 'development-only'
        self.assertNotIn('MARKER', self.app.config)
        with development.app_context():
            self.assertEqual(inspect(db.engine).get_table_names(), [])
            engine = db.engine
            db.session.execute(text('CREATE TABLE isolated (id INTEGER)'))
            db.session.commit()
        with self.app.app_context():
            self.assertIsNot(engine, db.engine)
            self.assertEqual(inspect(db.engine).get_table_names(), [])
        engine.dispose()
        for application in (development, self.app):
            self.assertEqual(application.test_client().get('/homepage').status_code, 200)

    def test_testing_ignores_database_environment_and_keeps_csrf(self):
        with patch.dict('os.environ', {'DATABASE_URL': 'sqlite:///must-not-open.sqlite'}):
            application = create_app('testing')
        self.assertEqual(application.config['SQLALCHEMY_DATABASE_URI'], 'sqlite:///:memory:')
        self.assertTrue(application.config['WTF_CSRF_ENABLED'])
        with application.app_context():
            db.engine.dispose()

    def test_production_settings_and_invalid_mode(self):
        application = create_app('production', {'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})
        self.assertFalse(application.debug)
        self.assertTrue(application.config['SESSION_COOKIE_SECURE'])
        with application.app_context():
            db.engine.dispose()
        with self.assertRaises(ValueError):
            create_app('unknown')

    def test_global_404_template_and_status(self):
        for path in ['/does-not-exist', '/products/999']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 404)
            self.assertIn('Сторінку не знайдено', response.text)
            self.assertIn('href="/homepage"', response.text)


if __name__ == '__main__':
    unittest.main()
