from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from flask_login import UserMixin
from werkzeug.security import check_password_hash

from app.extensions import bcrypt, db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    # Store only a password hash; use set_password() to assign a password.
    password: Mapped[str] = mapped_column(String(255), nullable=False)

    posts: Mapped[list['Post']] = relationship('Post', back_populates='author')

    def set_password(self, password: str) -> None:
        if not password or len(password.encode('utf-8')) > 72:
            raise ValueError('Пароль має містити від 1 до 72 байтів UTF-8.')
        self.password = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password: str) -> bool:
        try:
            if self.password.startswith(('$2a$', '$2b$', '$2y$')):
                return bcrypt.check_password_hash(self.password, password)
            # Lab 8 accounts retain their original scrypt/pbkdf2 Werkzeug hashes.
            if self.password.startswith(('scrypt:', 'pbkdf2:')):
                return check_password_hash(self.password, password)
        except (ValueError, TypeError):
            return False
        return False

    def __repr__(self):
        return f'<User id={self.id} username={self.username!r}>'


@login_manager.user_loader
def load_user(user_id):
    try:
        value = int(user_id)
    except (ValueError, TypeError):
        return None
    if value <= 0 or value > 9223372036854775807:
        return None
    return db.session.get(User, value)
