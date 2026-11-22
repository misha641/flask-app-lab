from sqlalchemy import select
from app import db
from app.posts.models import Post, Tag, utc_now
from app.users.models import User
users = db.session.scalars(select(User).order_by(User.id)).all()
tags = db.session.scalars(select(Tag).order_by(Tag.id)).all()
posts = db.session.scalars(select(Post).order_by(Post.id)).all()
assert len(users) >= 2 and len(tags) >= 3
for number in range(len(posts), 5):
    post = Post(title=f'ORM practice {number + 1}', content='Additional post for comparing relationship loading.', posted=utc_now(), category='tech', is_active=True)
    post.author = users[number % len(users)]
    db.session.add(post)
    posts.append(post)
for index, post in enumerate(posts):
    if post.author is None:
        post.author = users[index % len(users)]
    if not post.tags:
        post.tags.append(tags[index % len(tags)])
for tag in tags[:2]:
    if tag not in posts[0].tags:
        posts[0].tags.append(tag)
if tags[0] not in posts[1].tags:
    posts[1].tags.append(tags[0])
db.session.commit()
print('PREPARED:', len(posts), 'posts;', len(users), 'authors;', len(tags), 'tags')
for p in posts:
    print(p.id, p.title, p.author.username, [t.name for t in p.tags])
