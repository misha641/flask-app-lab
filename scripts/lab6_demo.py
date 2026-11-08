r"""Безпечне повторення навчальних команд на новій тимчасовій SQL-базі.

Запуск із кореня: .\.venv\Scripts\python.exe scripts/lab6_demo.py shell
або:             .\.venv\Scripts\python.exe scripts/lab6_demo.py migrations
"""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap

ROOT = Path(__file__).resolve().parent.parent
INITIAL = '7524bd91b119'
HEAD = '634fe0f3d2aa'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('part', choices=['shell', 'migrations'])
    part = parser.parse_args().part
    directory = ROOT / 'screenshots' / 'lab6'
    directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    log = directory / f'repeat-{part}-{timestamp}.txt'

    with tempfile.TemporaryDirectory(prefix='lab6-demo-') as temporary:
        folder = Path(temporary).resolve()
        assert folder.parent == Path(tempfile.gettempdir()).resolve()
        assert folder.name.startswith('lab6-demo-')
        database = folder / 'data.sqlite'
        assert not database.exists()
        environment = dict(os.environ, FLASK_APP='run.py', FLASK_CONFIG='development',
                           DATABASE_URL='sqlite:///' + database.as_posix(), PYTHONIOENCODING='utf-8')

        def record(value):
            print(value, flush=True)
            with log.open('a', encoding='utf-8') as stream:
                stream.write(value + '\n')

        def run(*arguments, source=None):
            command = [sys.executable, '-m', 'flask', *arguments]
            record('COMMAND: ' + subprocess.list2cmdline(command))
            stdin = None
            if source is not None:
                # Один exec: при помилці shell припиняє всю вправу, не продовжує очищення.
                source = textwrap.dedent(source).strip()
                guard = ('from pathlib import Path\nfrom app import db\n'
                         f'assert Path(db.engine.url.database).resolve() == Path({str(database)!r})\n')
                guarded = guard + source
                guarded = ('try:\n' + textwrap.indent(guarded, '    ') +
                           '\nexcept Exception:\n    import traceback\n    traceback.print_exc()\n'
                           '    raise SystemExit(1)\nraise SystemExit(0)')
                stdin = f'exec({guarded!r})\n'
                record('SHELL SOURCE:\n' + guard + source)
            result = subprocess.run(command, input=stdin, cwd=ROOT, env=environment,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    encoding='utf-8', errors='replace')
            record(result.stdout)
            record(f'EXIT CODE: {result.returncode}\n')
            result.check_returncode()

        record(f'Temporary database only: {database}')
        if part == 'shell':
            run('shell', source='''
                from sqlalchemy import inspect
                from app.posts.models import Post
                assert not Path(db.engine.url.database).exists()
                db.create_all()
                print('Columns (current model):', [c['name'] for c in inspect(db.engine).get_columns('posts')])
                first = Post(title='DEMO Flask', content='First temporary post', category='news')
                second = Post(title='DEMO SQLAlchemy', content='Second temporary post', category='tech')
                db.session.add_all([first, second])
                db.session.commit()
                stmt = db.select(Post).order_by(Post.title.asc())
                print(stmt)
                print('All posts:', db.session.scalars(stmt).all())
                selected = db.session.scalar(db.select(Post).where(Post.id == first.id))
                print('Selected:', selected)
                print('get_or_404:', db.get_or_404(Post, selected.id))
                deleted_id = second.id
                db.session.delete(second)
                db.session.commit()
                assert db.session.get(Post, deleted_id) is None
                print('After deletion:', db.session.scalars(db.select(Post)).all())
                db.drop_all()
                print('After drop_all:', inspect(db.engine).get_table_names())
                db.session.remove()
                db.engine.dispose()
            ''')
        else:
            run('db', '--help')
            run('db', 'upgrade', INITIAL)
            run('shell', source=f'''
                from sqlalchemy import inspect, text
                columns = [c['name'] for c in inspect(db.engine).get_columns('posts')]
                print('Initial columns:', columns)
                assert set(columns) == {{'id', 'title', 'content', 'posted', 'category'}}
                print('Initial revision:', db.session.execute(text('SELECT version_num FROM alembic_version')).scalar_one())
                db.session.execute(text("INSERT INTO posts (title,content,posted,category) VALUES ('DEMO before upgrade','Keep me','2026-01-02 10:00:00','news')"))
                db.session.commit()
            ''')
            run('db', 'upgrade')
            run('shell', source=f'''
                from sqlalchemy import inspect, text
                from app.posts.models import Post
                print('Final columns:', [(c['name'], c['default']) for c in inspect(db.engine).get_columns('posts')])
                post = db.session.scalar(db.select(Post))
                print('Existing row:', post.id, post.title, post.is_active, post.author)
                assert post.is_active is True and post.author == 'Anonymous'
                revision = db.session.execute(text('SELECT version_num FROM alembic_version')).scalar_one()
                print('Final revision:', revision)
                assert revision == {HEAD!r}
            ''')
            run('db', 'check')
        record('Finished. Only the newly created temporary directory will be removed.')
    record(f'Temporary directory removed: {not folder.exists()}')
    print(f'Transcript: {log}')


if __name__ == '__main__':
    main()
