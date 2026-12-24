from django.db.models import Count
from django.utils import timezone

from .models import Category, Post


def select_posts(posts=Post.objects):
    """Публикации со связанными объектами и числом комментариев."""
    return posts.select_related(
        'author', 'category', 'location'
    ).annotate(
        comment_count=Count('comments')
    ).order_by(*Post._meta.ordering)


def published_posts(posts=Post.objects):
    """Только публикации, доступные всем посетителям."""
    return select_posts(posts).filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    )


def fill_missing_category(post):
    """
    Подставить заглушку вместо удалённой категории.

    Автор видит такие публикации, а шаблоны строят ссылку на категорию
    и без slug завершаются ошибкой. Заглушка в базу не сохраняется.
    """
    if post.category is None:
        post.category = Category(
            title='Без категории', slug='no-category', is_published=False
        )
    return post
