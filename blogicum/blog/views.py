from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, UpdateView

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .mixins import CommentMixin, PostMixin
from .models import Category, Post
from .querysets import fill_missing_category, published_posts, select_posts

User = get_user_model()


def get_page(request, posts):
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def get_visible_post(user, post_id):
    """Автору доступна любая его публикация, остальным — опубликованные."""
    post = get_object_or_404(select_posts(), pk=post_id)
    if post.author != user:
        post = get_object_or_404(published_posts(), pk=post_id)
    return fill_missing_category(post)


def render_post(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.select_related('author'),
    })


def index(request):
    return render(request, 'blog/index.html', {
        'page_obj': get_page(request, published_posts())
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': get_page(request, published_posts(category.posts)),
    })


def profile(request, username):
    author = get_object_or_404(User, username=username)
    select = select_posts if request.user == author else published_posts
    page_obj = get_page(request, select(author.posts))
    for post in page_obj:
        fill_missing_category(post)
    return render(request, 'blog/profile.html', {
        'profile': author,
        'page_obj': page_obj,
    })


def post_detail(request, post_id):
    post = get_visible_post(request.user, post_id)
    return render_post(request, post, CommentForm())


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_visible_post(request.user, post_id)
    form = CommentForm(request.POST)
    if not form.is_valid():
        return render_post(request, post, form)
    form.instance.author = request.user
    form.instance.post_id = post.pk
    form.save()
    return redirect('blog:post_detail', post_id=post_id)


class RegistrationView(CreateView):
    form_class = UserCreationForm
    template_name = 'registration/registration_form.html'
    success_url = reverse_lazy('login')


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = 'blog/user.html'

    def get_object(self, queryset=None):
        # Отдельная копия: при ошибке в форме request.user не изменится.
        return User.objects.get(pk=self.request.user.pk)

    def get_success_url(self):
        return reverse('blog:profile', args=(self.object.username,))


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/create.html'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', args=(self.request.user.username,))


class PostUpdateView(PostMixin, UpdateView):
    form_class = PostForm

    def get_success_url(self):
        return reverse('blog:post_detail', args=(self.object.pk,))


class PostDeleteView(PostMixin, DeleteView):
    success_url = reverse_lazy('blog:index')

    def get_context_data(self, **kwargs):
        # Шаблон create.html выводит удаляемый пост из form.instance.
        return super().get_context_data(
            **{**kwargs, 'form': PostForm(instance=self.object)}
        )


class CommentUpdateView(CommentMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(CommentMixin, DeleteView):
    pass
