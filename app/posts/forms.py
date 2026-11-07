from flask_wtf import FlaskForm
from wtforms import BooleanField, DateTimeLocalField, SelectChoice, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length

from .models import CATEGORIES, utc_now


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
    submit = SubmitField('Зберегти пост')
