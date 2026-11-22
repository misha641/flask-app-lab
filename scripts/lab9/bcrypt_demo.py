from pathlib import Path
from sqlalchemy import select
from werkzeug.security import generate_password_hash
from app import db
from app.users.models import User

assert Path(db.engine.url.database).resolve() == Path('instance/data.sqlite').resolve()
user = db.session.scalar(select(User).where(User.username == 'lab9_shell'))
if user is None:
    user = User(username='lab9_shell', email='lab9_shell@example.com')
    user.set_password('Lab9-Shell-Test!2026')
    db.session.add(user)
    db.session.commit()
    print('Created test user in local SQLite')
else:
    print('Using existing test user; no duplicate created')
db.session.remove()
user = db.session.scalar(select(User).where(User.username == 'lab9_shell'))
print('User:', user.id, user.username, user.email)
print('Hash format: bcrypt' if user.password.startswith('$2b$') else 'Unexpected hash format')
print('Correct password:', user.check_password('Lab9-Shell-Test!2026'))
print('Wrong password:', user.check_password('incorrect-password'))
assert user.password.startswith('$2b$')
assert user.check_password('Lab9-Shell-Test!2026') is True
assert user.check_password('incorrect-password') is False
for method in ('scrypt', 'pbkdf2:sha256'):
    legacy = User(username='not-saved', email='not-saved@example.com')
    legacy.password = generate_password_hash('Legacy-Test!2026', method=method)
    assert legacy.check_password('Legacy-Test!2026')
    assert not legacy.check_password('incorrect-password')
    print('Werkzeug compatibility:', method, 'PASS')
