from pathlib import Path
from sqlalchemy import select
from app import db
from app.posts.models import Post
from app.users.models import User

assert Path(db.engine.url.database).resolve() == Path('instance/data.sqlite').resolve()
for user_id in (2, 1):
    user = db.session.get(User, user_id)
    print(f'User id={user_id}: {user.username if user else "NOT FOUND"}')
    posts = db.session.scalars(select(Post).where(Post.author_id == user_id).order_by(Post.id)).all()
    if not posts:
        print('EMPTY: no posts')
    for post in posts:
        print(f'  id={post.id}; title={post.title}')
