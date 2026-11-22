from sqlalchemy import select
from app import db
from app.posts.models import Post
p = db.session.get(Post, 3)
assert p.author_id == 1
print('POINT 8:', p.id, p.title, p.author_id, p.author.username)
p = db.session.get(Post, 4)
assert p.author_id == 1
assert [tag.name for tag in p.tags] == ['Python', 'SQLAlchemy']
print('POINT 11:', p.id, p.title, p.author.username, [(t.id, t.name) for t in p.tags])
