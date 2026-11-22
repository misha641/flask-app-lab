"""Конфігурація середовищ. Секрет і адреса SQL-бази читаються у factory."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Config:
    SECRET_KEY = None
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///data.sqlite'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CONTACT_LOG = PROJECT_ROOT / 'logs' / 'contacts.log'
    PRODUCTS_DB = PROJECT_ROOT / 'data' / 'products.json'
    PRODUCT_UPLOAD_DIR = PROJECT_ROOT / 'app' / 'products' / 'static' / 'uploads'
    MAX_CONTENT_LENGTH = 6 * 1024 * 1024


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    BCRYPT_LOG_ROUNDS = 4
    SECRET_KEY = 'test-only-key-not-for-server'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True


configurations = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
}
