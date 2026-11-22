from sqlalchemy import select
from app import db
from app.posts.models import Post, Tag
from app.users.models import User
from support import IsolatedAppTestCase


class Lab8RelationshipTests(IsolatedAppTestCase):
    def setUp(self):
        super().setUp()
        with self.app.app_context():
            db.create_all()
            for name in ('misha', 'olha'):
                user = User(username=name, email=name+'@example.com')
                user.set_password('test-password')
                db.session.add(user)
            db.session.add_all([Tag(name='Python'), Tag(name='Flask'), Tag(name='SQLAlchemy')])
            db.session.commit()

    def values(self, **changes):
        return dict(title='Relationships test', content='Content', category='tech',
                    publish_date='2026-11-22T12:00', enabled='y', author_id='2', tags=['1','3'], **changes)

    def test_form_saves_two_tags_and_edit_prefills_and_replaces_them(self):
        response = self.client.post('/post/create', data=self.values())
        self.assertEqual(response.status_code,302)
        with self.app.app_context():
            post=db.session.scalar(select(Post))
            post_id=post.id
            self.assertEqual(post.author.username,'olha')
            self.assertEqual([tag.name for tag in post.tags],['Python','SQLAlchemy'])
            self.assertIn(post,post.tags[0].posts)
        page=self.client.get(f'/post/{post_id}/update')
        self.assertEqual(page.status_code,200)
        self.assertIn('<option selected value="1">Python</option>',page.text)
        self.assertIn('<option selected value="3">SQLAlchemy</option>',page.text)
        data=self.values()
        data.update(tags=['2'],author_id='1')
        self.assertEqual(self.client.post(f'/post/{post_id}/update',data=data).status_code,302)
        with self.app.app_context():
            post=db.session.get(Post,post_id)
            self.assertEqual(post.author.username,'misha')
            self.assertEqual([t.name for t in post.tags],['Flask'])
        page=self.client.get(f'/post/{post_id}')
        self.assertIn('class="post-tag">Flask',page.text)

    def test_unknown_author_and_tags_are_rejected_without_writes(self):
        for changes in ({'author_id':'999'},{'tags':['999']}):
            data=self.values()
            data.update(changes)
            response=self.client.post('/post/create',data=data)
            self.assertEqual(response.status_code,200)
            self.assertIn('is-invalid',response.text)
        with self.app.app_context():
            self.assertEqual(db.session.scalars(select(Post)).all(),[])
