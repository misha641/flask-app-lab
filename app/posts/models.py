from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db

CATEGORIES = [('news', 'Новини'), ('publication', 'Публікації'),
              ('tech', 'Технології'), ('other', 'Інше')]


def utc_now():
    # SQLite DateTime зберігає naive datetime. Усі дати цього модуля — UTC.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Post(db.Model):
    __tablename__ = 'posts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    posted: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    category: Mapped[str] = mapped_column(
        Enum('news', 'publication', 'tech', 'other', name='post_category',
             create_constraint=True, validate_strings=True),
        default='other', nullable=False,
    )

    def __repr__(self):
        return f'<Post id={self.id} title={self.title!r}>'
