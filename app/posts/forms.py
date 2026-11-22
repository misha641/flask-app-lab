from flask_wtf import FlaskForm
from wtforms import BooleanField, DateTimeLocalField, SelectChoice, SelectField, SelectMultipleField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length

from sqlalchemy import select
from app.extensions import db
from app.users.models import User

from .models import CATEGORIES, Tag, utc_now


class PostForm(FlaskForm):
    title = StringField('Заголовок', filters=[lambda value: value.strip() if value else value], validators=[
        DataRequired(message='Вкажіть заголовок.'),
        Length(min=2, max=150, message='Заголовок має містити від 2 до 150 символів.'),
    ])
    content = TextAreaField('Текст поста', validators=[DataRequired(message='Напишіть текст поста.')],
                           render_kw={'rows': 5, 'cols': 40})
    enabled = BooleanField('Активний пост', default=True)
    publish_date = DateTimeLocalField('Дата публікації (UTC)', format='%Y-%m-%dT%H:%M',
                                      default=utc_now, validators=[DataRequired(message='Вкажіть коректні дату й час.')])
    category = SelectField('Категорія', choices=[SelectChoice(value, label) for value, label in CATEGORIES],
                           default='other', validators=[DataRequired(message='Оберіть категорію.')])
    author_id = SelectField('Автор', coerce=int, validators=[DataRequired(message='Оберіть автора.')])

    tags = SelectMultipleField("Tags", coerce=int, render_kw={"size": 4})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.author_id.choices = [(user.id, user.username) for user in db.session.scalars(select(User).order_by(User.id))]

        self.tags.choices = [(tag.id, tag.name) for tag in db.session.scalars(select(Tag).order_by(Tag.id))]

    submit = SubmitField('Зберегти пост')
