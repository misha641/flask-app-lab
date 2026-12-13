import os

from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError

from .config import PROJECT_ROOT, configurations
from .extensions import bcrypt, csrf, db, login_manager, migrate


def create_app(config_name=None, config_overrides=None):
    load_dotenv(PROJECT_ROOT / '.env')
    config_name = config_name or os.environ.get('FLASK_CONFIG', 'development')
    if config_name not in configurations:
        raise ValueError(f'Невідома конфігурація: {config_name}')
    app = Flask(__name__, instance_path=str(PROJECT_ROOT / 'instance'))
    app.config.from_object(configurations[config_name])
    # Testing завжди має власну базу; DATABASE_URL не може спрямувати його в робочу.
    if config_name != 'testing':
        app.config.update(
            SECRET_KEY=os.environ.get('SECRET_KEY'),
            SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///data.sqlite'),
        )
    app.config['SQLALCHEMY_ECHO'] = os.environ.get('SQLALCHEMY_ECHO', '').lower() in {'1', 'true', 'yes'}
    if config_overrides:
        app.config.update(config_overrides)
    if not app.config['SECRET_KEY']:
        raise RuntimeError('Налаштуйте SECRET_KEY у змінній середовища або локальному .env.')

    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    db.init_app(app)
    migrate.init_app(app, db)

    from .views import register_routes
    from .users import users_bp
    from .products import products_bp
    from .posts import post_bp
    from .posts.models import Post, Tag
    from .users.models import User

    from .products.shop import shop_home
    from .products.shop_seed import seed
    from .cart import bp as cart_bp
    from .orders import bp as orders_bp, mail
    from .admin import bp as management_bp, setup

    app.config.update(MAIL_SERVER=os.getenv('MAIL_SERVER','127.0.0.1'),
                      MAIL_PORT=int(os.getenv('MAIL_PORT','1025')),
                      MAIL_DEFAULT_SENDER='techora@localhost',
                      TECHORA_SMTP=os.getenv('TECHORA_SMTP')=='1')
    mail.init_app(app)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(management_bp)
    setup(app)
    app.cli.add_command(seed)
    app.add_url_rule('/',endpoint='storefront',view_func=shop_home)
    register_routes(app)
    app.register_blueprint(users_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(post_bp)
    from .users.views import profile
    app.add_url_rule('/account', endpoint='account', view_func=profile)

    @app.errorhandler(404)
    def not_found(error):
        return render_template('404.html', title='Сторінку не знайдено'), 404

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template('error.html', title='Форму не підтверджено',
                               message='Токен форми відсутній, неправильний або застарів. Оновіть сторінку та повторіть дію.'), 400

    @app.errorhandler(413)
    def upload_too_large(error):
        return render_template('error.html', title='Завеликий файл',
                               message='Зображення має бути не більше 5 МБ. Поверніться до форми та оберіть менший файл.'), 413

    @app.shell_context_processor
    def shell_context():
        return {'db': db, 'Post': Post, 'User': User, 'Tag': Tag}

    return app
