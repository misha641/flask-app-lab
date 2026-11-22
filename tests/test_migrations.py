from pathlib import Path

from flask_migrate import upgrade
from sqlalchemy import inspect, text

from app import create_app, db
from app.posts.models import Post
from support import IsolatedAppTestCase

MIGRATIONS = str(Path(__file__).resolve().parent.parent / 'migrations')
INITIAL = '7524bd91b119'
HEAD = '634fe0f3d2aa'


class MigrationTests(IsolatedAppTestCase):
    def setUp(self):
        super().setUp()
        self.close_database()
        self.app = create_app('testing', {
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + (self.directory / 'posts.sqlite').as_posix(),
        })

    def test_two_migrations_preserve_existing_record_and_backfill_defaults(self):
        with self.app.app_context():
            self.assertEqual(inspect(db.engine).get_table_names(), [])
            upgrade(directory=MIGRATIONS, revision=INITIAL)
            self.assertEqual({c['name'] for c in inspect(db.engine).get_columns('posts')},
                             {'id', 'title', 'content', 'posted', 'category'})
            db.session.execute(text("INSERT INTO posts (id,title,content,posted,category) "
                                    "VALUES (7,'Before upgrade','Keep this text','2026-01-02 10:00:00','tech')"))
            db.session.commit()
            upgrade(directory=MIGRATIONS, revision=HEAD)
            post = db.session.execute(text('SELECT * FROM posts WHERE id=7')).one()
            self.assertEqual(post.title, 'Before upgrade')
            self.assertEqual(post.content, 'Keep this text')
            self.assertEqual(str(post.posted)[:4], '2026')
            self.assertTrue(post.is_active)
            self.assertEqual(post.author, 'Anonymous')
            self.assertEqual(db.session.execute(text('SELECT version_num FROM alembic_version')).scalar_one(), HEAD)
            self.assertEqual(len(inspect(db.engine).get_columns('posts')), 7)

    def test_both_migrations_apply_to_clean_database_and_upgrade_is_repeatable(self):
        with self.app.app_context():
            upgrade(directory=MIGRATIONS, revision=HEAD)
            upgrade(directory=MIGRATIONS, revision=HEAD)
            self.assertEqual(inspect(db.engine).get_table_names(), ['alembic_version', 'posts'])
            db.session.execute(text("INSERT INTO posts(title,content,posted,category) VALUES ('After upgrade','Defaults','2026-01-02 10:00:00','other')"))
            db.session.commit()
            post = db.session.execute(text('SELECT * FROM posts')).one()
            self.assertTrue(post.is_active)
            self.assertEqual(post.author, 'Anonymous')
            self.assertEqual(post.category, 'other')
            self.assertIsNotNone(post.posted)
