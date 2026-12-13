import re

from flask import current_app, flash, redirect, render_template, request, session, url_for

from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from . import users_bp
from .forms import LoginForm, RegistrationForm
from .models import User

COOKIE_PREFIX = 'lab4_'
THEME_COOKIE = 'lab4_theme'
MAX_COOKIE_AGE = 365 * 24 * 60 * 60


def cookie_name(key):
    """Навчальні cookies мають спільний префікс і безпечну ASCII-назву."""
    if key.startswith(COOKIE_PREFIX):
        key = key[len(COOKIE_PREFIX):]
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', key):
        return None
    return COOKIE_PREFIX + key


@users_bp.route('/hi/<string:name>')
def greetings(name):
    name = name.upper()
    age = request.args.get("age", None, int)
    return render_template('users/hi.html', title='Привітання', name=name, age=age)


@users_bp.route('/admin')
def admin():
    return redirect(url_for('users.greetings', name='administrator', age=45))


@users_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('account'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash('Користувач із таким ім’ям або email уже існує.', 'danger')
        else:
            flash('Реєстрація успішна! Увійдіть до свого облікового запису.', 'success')
            return redirect(url_for('users.login'))
    return render_template('users/register.html', title='Реєстрація', form=form)


@users_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('account'))
    form = LoginForm()
    if request.method == 'POST':
        if form.validate_on_submit():
            user = db.session.scalar(select(User).where(func.lower(User.username) == form.username.data))
            if user is not None and user.check_password(form.password.data):
                basket = session.get('basket', {})
                session.clear()
                if basket:
                    session['basket'] = basket
                login_user(user)
                flash('Вхід виконано успішно.', 'success')
                return redirect(url_for('account'))
        flash('Неправильне ім’я користувача або пароль.', 'danger')
        return redirect(url_for('users.login'))
    notices = {
        'cookies-cleared': 'Попередні cookies цього застосунку видалено. Вхід завершено; сторонні cookies залишено. Форма входу створила нову анонімну сесію для CSRF.',
        'session-cleared': 'Cookie сесії видалено. Вхід завершено. Форма входу створила нову анонімну сесію для CSRF.',
    }
    return render_template('users/login.html', title='Вхід', form=form,
                           notice=notices.get(request.args.get('notice')))


@users_bp.route('')
@users_bp.route('/list')
@login_required
def user_list():
    users = db.session.scalars(select(User).order_by(User.id)).all()
    return render_template('users/list.html', title='Користувачі', users=users, user_count=len(users))


@users_bp.route('/profile')
@login_required
def profile():
    theme = request.cookies.get(THEME_COOKIE, 'light')
    if theme not in ('light', 'dark'):
        theme = 'light'
    return render_template('users/account.html', title='Профіль', theme=theme)


@users_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    session.clear()
    flash('Ви вийшли з профілю.', 'info')
    return redirect(url_for('users.login'))


@users_bp.route('/cookies/add', methods=['POST'])
@login_required
def add_cookie():
    key = request.form.get('key', '')
    name = cookie_name(key)
    value = request.form.get('value', '')
    max_age = request.form.get('max_age', type=int)
    if current_app.config['SESSION_COOKIE_NAME'] in (key, name) or name == THEME_COOKIE:
        flash('Службову cookie сесії або теми не можна перезаписати цією формою.', 'danger')
    elif name is None:
        flash('Ключ має містити 1–40 латинських літер, цифр, дефісів або підкреслень.', 'danger')
    elif max_age is None or not 1 <= max_age <= MAX_COOKIE_AGE:
        flash('Термін дії має бути цілим числом від 1 до 31536000 секунд.', 'danger')
    elif len(value.encode('utf-8')) > 512 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        flash('Значення має містити до 512 байтів UTF-8 без керівних символів.', 'danger')
    else:
        flash(f'Cookie {name} додано на {max_age} секунд.', 'success')
        response = redirect(url_for('users.profile'))
        response.set_cookie(name, value, max_age=max_age, path='/', httponly=True, samesite='Lax')
        return response
    return redirect(url_for('users.profile'))


@users_bp.route('/cookies/delete', methods=['POST'])
@login_required
def delete_cookie():
    key = request.form.get('key', '')
    session_name = current_app.config['SESSION_COOKIE_NAME']
    if key == session_name:
        logout_user()
        session.clear()
        response = redirect(url_for('users.login', notice='session-cleared'))
        response.delete_cookie(session_name, path='/')
        return response
    name = cookie_name(key)
    if name is None:
        flash('Вкажіть коректний ключ cookie: латинські літери, цифри, дефіс або підкреслення; до 40 символів.', 'danger')
    elif name not in request.cookies:
        flash('Такої cookie застосунку немає.', 'warning')
    else:
        flash(f'Cookie {name} видалено.', 'success')
        response = redirect(url_for('users.profile'))
        response.delete_cookie(name, path='/')
        return response
    return redirect(url_for('users.profile'))


@users_bp.route('/cookies/delete-all', methods=['POST'])
@login_required
def delete_all_cookies():
    logout_user()
    session.clear()
    response = redirect(url_for('users.login', notice='cookies-cleared'))
    session_name = current_app.config['SESSION_COOKIE_NAME']
    for name in request.cookies:
        if name.startswith(COOKIE_PREFIX) or name == session_name:
            response.delete_cookie(name, path='/')
    return response


@users_bp.route('/theme', methods=['POST'])
@login_required
def change_theme():
    theme = request.form.get('theme')
    response = redirect(url_for('users.profile'))
    if theme not in ('light', 'dark'):
        flash('Оберіть світлу або темну тему.', 'danger')
    else:
        response.set_cookie(THEME_COOKIE, theme, max_age=MAX_COOKIE_AGE, path='/', httponly=True, samesite='Lax')
        flash('Тему профілю збережено.', 'success')
    return response
