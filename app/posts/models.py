from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db

CATEGORIES = [('news', 'Новини'), ('publication', 'Публікації'),
              ('tech', 'Технології'), ('other', 'Інше')]


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


post_tags = db.Table(
    'post_tags',
    db.Column('post_id', Integer, ForeignKey('posts.id'), primary_key=True),
    db.Column('tag_id', Integer, ForeignKey('tags.id'), primary_key=True),
)


class Tag(db.Model):
    __tablename__ = 'tags'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    posts: Mapped[list['Post']] = relationship('Post', secondary=post_tags, back_populates='tags')

    def __repr__(self):
        return f'<Tag id={self.id} name={self.name!r}>'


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
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true(), nullable=False)
    author_id: Mapped[int | None] = mapped_column(ForeignKey('users.id'), nullable=True)
    author: Mapped['User | None'] = relationship('User', back_populates='posts')

    tags: Mapped[list['Tag']] = relationship('Tag', secondary=post_tags, back_populates='posts', order_by='Tag.id')

    def __repr__(self):
        return f'<Post id={self.id} title={self.title!r}>'
