from sqlalchemy import select
from app import db
from app.posts.models import Post, Tag

for name in ('Python', 'Flask', 'SQLAlchemy'):
    if db.session.scalar(select(Tag).where(Tag.name == name)) is None:
        db.session.add(Tag(name=name))
db.session.flush()
tags = db.session.scalars(select(Tag).order_by(Tag.id)).all()
posts = db.session.scalars(select(Post).order_by(Post.id)).all()
for post, chosen in ((posts[0], tags[:2]), (posts[1], [tags[0], tags[2]])):
    for tag in chosen:
        if tag not in post.tags:
            post.tags.append(tag)
db.session.commit()
db.session.remove()
post = db.session.get(Post, 1)
print('TAGS FOR POST:', post.id, post.title, [(tag.id, tag.name) for tag in post.tags])
tag = db.session.scalar(select(Tag).where(Tag.name == 'Python'))
print('POSTS FOR TAG:', tag.id, tag.name, [(p.id, p.title) for p in sorted(tag.posts, key=lambda p:p.id)])
