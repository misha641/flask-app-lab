from flask_migrate import downgrade, upgrade
from sqlalchemy import inspect, text

from app import create_app, db
from app.posts.models import Post
from app.users.models import User
from support import IsolatedAppTestCase
from test_migrations import HEAD, MIGRATIONS


class UserModelTests(IsolatedAppTestCase):
    def test_users_migration_and_password_hash_preserve_posts(self):
        self.close_database()
        self.app = create_app('testing', {
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + (self.directory / 'users.sqlite').as_posix(),
        })
        with self.app.app_context():
            upgrade(directory=MIGRATIONS, revision=HEAD)
            db.session.execute(text("INSERT INTO posts(title,content,posted,category) VALUES ('Keep post','Unchanged','2026-01-02 10:00:00','other')"))
            db.session.commit()
            before = db.session.execute(text('SELECT * FROM posts')).all()
            db.session.remove()
            upgrade(directory=MIGRATIONS, revision='a32261450315')
            self.assertEqual([c['name'] for c in inspect(db.engine).get_columns('users')],
                             ['id', 'username', 'email', 'password'])
            user = User(username='testuser', email='test@example.com')
            user.set_password('test-password')
            db.session.add(user)
            db.session.commit()
            db.session.expire_all()
            saved = db.session.execute(db.select(User)).scalar_one()
            self.assertNotEqual(saved.password, 'test-password')
            self.assertTrue(saved.check_password('test-password'))
            self.assertFalse(saved.check_password('wrong-password'))
            self.assertEqual(db.session.execute(text('SELECT * FROM posts')).all(), before)
            db.session.remove()
            downgrade(directory=MIGRATIONS, revision=HEAD)
            self.assertNotIn('users', inspect(db.engine).get_table_names())
            self.assertEqual(db.session.execute(text('SELECT * FROM posts')).all(), before)
