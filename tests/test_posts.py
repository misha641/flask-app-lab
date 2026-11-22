from datetime import datetime
from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from app import db
from app.posts.models import Post
from app.users.models import User
from support import IsolatedAppTestCase


class PostTests(IsolatedAppTestCase):
    def setUp(self):
        super().setUp()
        with self.app.app_context():
            db.create_all()
            for name in ('Original author', 'misha'):
                user = User(username=name, email=name.replace(' ', '') + '@example.com')
                user.set_password('test-password')
                db.session.add(user)
            db.session.commit()

    def values(self, **changes):
        return {'title': 'Навчальний пост', 'content': 'Повний текст публікації.',
                'enabled': 'y', 'publish_date': '2026-11-07T12:30', 'category': 'tech', 'author_id': '1', **changes}

    def seed(self, **changes):
        with self.app.app_context():
            post = Post(**{'title': 'Original title', 'content': 'Original content',
                           'posted': datetime(2026, 1, 2, 10, 30), 'category': 'news',
                           'author_id': 1, 'is_active': True, **changes})
            db.session.add(post)
            db.session.commit()
            return post.id

    def records(self):
        with self.app.app_context():
            return [{column.name: getattr(post, column.name) for column in Post.__table__.columns}
                    for post in db.session.scalars(db.select(Post).order_by(Post.id))]

    def test_create_post_selected_author_and_prg(self):
        response = self.client.post('/post/create', data=self.values(author='forged'))
        self.assertEqual(response.status_code, 302)
        post, = self.records()
        self.assertEqual(response.location, f"/post/{post['id']}")
        self.assertEqual(post['author_id'], 1)
        self.assertEqual(post['title'], 'Навчальний пост')
        self.assertEqual(post['posted'], datetime(2026, 11, 7, 12, 30))
        self.assertTrue(post['is_active'])
        page = self.client.get(response.location)
        self.assertIn('Пост додано.', page.text)
        self.assertIn('alert-success', page.text)
        self.client.get(response.location)
        self.assertEqual(len(self.records()), 1)

    def test_author_comes_from_selected_user_not_login_session(self):
        self.client.post('/users/login', data={'username': 'misha', 'password': 'lab4pass'})
        self.client.post('/post/create', data=self.values(author='fake', author_id='2'))
        self.assertEqual(self.records()[0]['author_id'], 2)
        self.assertIn('name="author_id"', self.client.get('/post/create').text)

    def test_list_active_posts_by_date_descending_and_excerpt(self):
        older = self.seed(title='Old active', posted=datetime(2025, 1, 1), content='x'*100+'TAIL_ONLY_IN_DETAIL')
        newer = self.seed(title='New active', posted=datetime(2026, 1, 1))
        self.seed(title='Hidden draft', posted=datetime(2027, 1, 1), is_active=False)
        response = self.client.get('/post')
        self.assertEqual(response.status_code, 200)
        self.assertLess(response.text.index('New active'), response.text.index('Old active'))
        self.assertNotIn('Hidden draft', response.text)
        self.assertNotIn('TAIL_ONLY_IN_DETAIL', response.text)
        for post_id in (older, newer):
            self.assertIn(f'href="/post/{post_id}"', response.text)
        self.assertIn('href="/post/create"', response.text)

    def test_detail_full_text_author_date_category_and_escape(self):
        post_id = self.seed(content='x'*101+'<script>unsafe</script>')
        page = self.client.get(f'/post/{post_id}')
        self.assertEqual(page.status_code, 200)
        self.assertIn('x'*101, page.text)
        self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;', page.text)
        for value in ('Original author', '02.01.2026', 'Новини', f'/post/{post_id}/update', f'/post/{post_id}/delete'):
            self.assertIn(value, page.text)

    def test_update_prefills_mapped_fields(self):
        post_id = self.seed()
        page = self.client.get(f'/post/{post_id}/update')
        self.assertEqual(page.status_code, 200)
        self.assertIn('value="Original title"', page.text)
        self.assertIn('Original content', page.text)
        self.assertIn('2026-01-02T10:30', page.text)
        self.assertRegex(page.text, r'<input[^>]*checked[^>]*name="enabled"')

    def test_update_preserves_id_author_and_saves_unchecked_and_date(self):
        post_id = self.seed()
        values = self.values(title='Changed title', publish_date='2026-09-03T08:15', author='forged', id='999')
        values.pop('enabled')
        response = self.client.post(f'/post/{post_id}/update', data=values)
        self.assertEqual(response.status_code, 302)
        post, = self.records()
        self.assertEqual(post['id'], post_id)
        self.assertEqual(post['author_id'], 1)
        self.assertFalse(post['is_active'])
        self.assertEqual(post['posted'], datetime(2026, 9, 3, 8, 15))
        self.assertEqual(post['title'], 'Changed title')
        page = self.client.get(f'/post/{post_id}/update')
        self.assertNotRegex(page.text, r'<input[^>]*checked[^>]*name="enabled"')
        self.assertEqual(self.client.get(f'/post/{post_id}').status_code, 200)
        self.assertNotIn('Changed title', self.client.get('/post').text)

    def test_create_without_checkbox_is_inactive(self):
        values = self.values()
        values.pop('enabled')
        response = self.client.post('/post/create', data=values)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(self.records()[0]['is_active'])

    def test_invalid_forms_preserve_values_without_database_changes(self):
        post_id = self.seed()
        before = self.records()
        for path in ['/post/create', f'/post/{post_id}/update']:
            for changes in [{'title': ''}, {'title': 'x'}, {'title': 'x'*151}, {'content': '  '},
                            {'category': 'invalid'}, {'publish_date': ''}, {'publish_date': 'invalid-date'}]:
                with self.subTest(path=path, changes=changes):
                    values = self.values(**changes)
                    response = self.client.post(path, data=values)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn('is-invalid', response.text)
                    self.assertEqual(self.records(), before)
                    if 'title' not in changes:
                        self.assertIn('Навчальний пост', response.text)
                    if 'publish_date' not in changes:
                        self.assertIn('2026-11-07T12:30', response.text)

    def test_delete_get_only_confirms_and_cancel_links_back(self):
        post_id = self.seed()
        before = self.records()
        page = self.client.get(f'/post/{post_id}/delete')
        self.assertEqual(page.status_code, 200)
        self.assertIn('Original title', page.text)
        self.assertIn('method="post"', page.text)
        self.assertIn('name="csrf_token"', page.text)
        self.assertIn(f'href="/post/{post_id}"', page.text)
        self.assertEqual(self.records(), before)

    def test_delete_post_and_flash(self):
        post_id = self.seed()
        response = self.client.post(f'/post/{post_id}/delete', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.request.path, '/post')
        self.assertIn('Пост видалено.', response.text)
        self.assertEqual(self.records(), [])
        self.assertEqual(self.client.get(f'/post/{post_id}').status_code, 404)

    def test_csrf_missing_and_invalid_prevents_mutations(self):
        post_id = self.seed()
        before = self.records()
        for path in ['/post/create', f'/post/{post_id}/update', f'/post/{post_id}/delete']:
            for token in [None, 'invalid']:
                values = self.values()
                if token is not None:
                    values['csrf_token'] = token
                self.assertEqual(self.client.post(path, csrf=False, data=values).status_code, 400)
                self.assertEqual(self.records(), before)

    def test_unknown_ids_and_global_404(self):
        for suffix in ['', '/update', '/delete']:
            response = self.client.get('/post/999' + suffix)
            self.assertEqual(response.status_code, 404)
            self.assertIn('Сторінку не знайдено', response.text)
        for suffix in ['/update', '/delete']:
            self.assertEqual(self.client.post('/post/999' + suffix, data=self.values()).status_code, 404)

    def test_posts_assets_and_shared_navigation(self):
        for path, mimetype in [('/post/static/css/posts.css', 'text/css'),
                               ('/post/static/img/default.jpg', 'image/jpeg')]:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, mimetype)
            self.assertTrue(response.data)
            response.close()
        post_id = self.seed()
        for path in ['/post', '/post/create', f'/post/{post_id}', f'/post/{post_id}/update', f'/post/{post_id}/delete']:
            page = self.client.get(path).text
            self.assertIn('/post/static/css/posts.css', page)
            for url in ['/homepage', '/', '/contacts', '/products/', '/users/register', '/post']:
                self.assertIn(f'href="{url}"', page)
        self.assertIn('/post/static/img/default.jpg', self.client.get('/post').text)
        self.assertIn('href="/post"', self.client.get('/contacts').text)

    def test_failed_transactions_rollback_and_allow_next_request(self):
        post_id = self.seed()
        before = self.records()
        for path in ['/post/create', f'/post/{post_id}/update', f'/post/{post_id}/delete']:
            with patch.object(db.session, 'commit', side_effect=SQLAlchemyError('test failure')), \
                    patch.object(db.session, 'rollback', wraps=db.session.rollback) as rollback:
                response = self.client.post(path, data=self.values())
                self.assertEqual(response.status_code, 503)
                rollback.assert_called_once()
            self.assertEqual(self.records(), before)
            self.assertNotIn('alert-success', response.text)
        self.assertEqual(self.client.post('/post/create', data=self.values()).status_code, 302)
        self.assertEqual(len(self.records()), 2)
