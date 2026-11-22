from pathlib import Path
import json
from sqlalchemy import event, select
from sqlalchemy.orm import joinedload, selectinload
from app import db
from app.posts.models import Post

assert db.engine.echo is True, 'Set SQLALCHEMY_ECHO=1 before launching flask shell'
db.session.remove()
statements = []
def count_select(connection, cursor, statement, parameters, context, executemany):
    if statement.lstrip().upper().startswith('SELECT'):
        statements.append({'sql': statement, 'parameters': repr(parameters)})

event.listen(db.engine, 'before_cursor_execute', count_select)
rows = []
try:
    stmt = select(Post).options(joinedload(Post.author), selectinload(Post.tags)).order_by(Post.id)
    posts = db.session.scalars(stmt).all()
    for post in posts:
        row = {'id': post.id, 'title': post.title, 'author': post.author.username, 'tags': [tag.name for tag in post.tags]}
        rows.append(row)
        print(f"{row['id']} | {row['title']} | {row['author']} | {', '.join(row['tags'])}")
finally:
    event.remove(db.engine, 'before_cursor_execute', count_select)

result = {'variant': 'joinedload + selectinload', 'post_count': len(rows), 'select_count': len(statements), 'rows': rows}
print('MEASUREMENT:', json.dumps(result, ensure_ascii=False))
Path('reports/lab8/13_eager.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
Path('reports/lab8/13_eager.sql.log').write_text('\n\n'.join(f"-- SELECT {index + 1}; parameters={item['parameters']}\n{item['sql']}" for index, item in enumerate(statements)), encoding='utf-8')
