from flask_wtf import FlaskForm
from sqlalchemy import func, select
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp, ValidationError

from app.extensions import db
from .models import User


def normalize(value):
    return value.strip().lower() if value else value


class RegistrationForm(FlaskForm):
    username = StringField('Ім’я користувача', filters=[normalize], validators=[
        DataRequired(), Length(min=3, max=80),
        Regexp(r'^[a-z0-9_]+$', message='Використовуйте латинські літери, цифри та підкреслення.'),
    ], render_kw={'autocomplete': 'username'})
    email = StringField('Email', filters=[normalize], validators=[
        DataRequired(), Email(message='Вкажіть коректну адресу email.'), Length(max=120),
    ], render_kw={'autocomplete': 'email'})
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=8, max=72)],
                             render_kw={'autocomplete': 'new-password'})
    confirm_password = PasswordField('Повторіть пароль', validators=[
        DataRequired(), EqualTo('password', message='Паролі мають збігатися.'),
    ], render_kw={'autocomplete': 'new-password'})
    submit = SubmitField('Зареєструватися')

    def validate_username(self, field):
        if db.session.scalar(select(User.id).where(func.lower(User.username) == field.data)) is not None:
            raise ValidationError('Це ім’я користувача вже зареєстроване.')

    def validate_email(self, field):
        if db.session.scalar(select(User.id).where(func.lower(User.email) == field.data)) is not None:
            raise ValidationError('Ця адреса email вже зареєстрована.')

    def validate_password(self, field):
        if len(field.data.encode('utf-8')) > 72:
            raise ValidationError('Пароль має містити не більше 72 байтів UTF-8.')


class LoginForm(FlaskForm):
    username = StringField('Ім’я користувача', filters=[normalize], validators=[DataRequired()],
                           render_kw={'autocomplete': 'username'})
    password = PasswordField('Пароль', validators=[DataRequired()],
                             render_kw={'autocomplete': 'current-password'})
    submit = SubmitField('Увійти')
