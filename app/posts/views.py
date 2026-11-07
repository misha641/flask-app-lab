from flask import flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from . import post_bp
from .forms import PostForm
from .models import CATEGORIES, Post


@post_bp.route('')
def all_posts():
    posts = db.session.scalars(db.select(Post).where(Post.is_active.is_(True))
                               .order_by(Post.posted.desc(), Post.id.desc())).all()
    return render_template('posts/all_posts.html', title='Пости', posts=posts, categories=dict(CATEGORIES))


@post_bp.route('/<int:id>')
def detail_post(id):
    post = db.get_or_404(Post, id)
    return render_template('posts/detail_post.html', title=post.title, post=post, categories=dict(CATEGORIES))


def post_form(post=None):
    editing = post is not None
    title = 'Редагувати пост' if editing else 'Додати пост'
    form = PostForm(obj=post)
    if editing and request.method == 'GET':
        form.enabled.data = post.is_active
        form.publish_date.data = post.posted
    if form.validate_on_submit():
        saved_post = post if editing else Post(author=session.get('username') or 'Anonymous')
        # Явне зіставлення назв полів; id та author редагування не змінює.
        saved_post.title = form.title.data
        saved_post.content = form.content.data
        saved_post.category = form.category.data
        saved_post.is_active = form.enabled.data
        saved_post.posted = form.publish_date.data
        try:
            if not editing:
                db.session.add(saved_post)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('Не вдалося зберегти пост. Спробуйте пізніше.', 'danger')
            return render_template('posts/add_post.html', title=title, form=form, post=post), 503
        flash('Пост оновлено.' if editing else 'Пост додано.', 'success')
        return redirect(url_for('posts.detail_post', id=saved_post.id))
    if request.method == 'POST':
        flash('Перевірте позначені поля форми.', 'danger')
    return render_template('posts/add_post.html', title=title, form=form, post=post)


@post_bp.route('/create', methods=['GET', 'POST'])
def create_post():
    return post_form()


@post_bp.route('/<int:id>/update', methods=['GET', 'POST'])
def update_post(id):
    return post_form(db.get_or_404(Post, id))


@post_bp.route('/<int:id>/delete', methods=['GET', 'POST'])
def delete_post(id):
    post = db.get_or_404(Post, id)
    if request.method == 'POST':
        try:
            db.session.delete(post)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash('Не вдалося видалити пост. Спробуйте пізніше.', 'danger')
            return render_template('posts/delete_confirm.html', title='Видалити пост', post=post), 503
        flash('Пост видалено.', 'success')
        return redirect(url_for('posts.all_posts'))
    return render_template('posts/delete_confirm.html', title='Видалити пост', post=post)
