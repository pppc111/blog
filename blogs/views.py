from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from .forms import BlogPostForm, RegistrationForm
from .models import BlogPost


def register(request):
    if request.user.is_authenticated:
        return redirect('blogs:index')
    form = RegistrationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '账号已创建，请登录。')
        return redirect('login')
    return render(request, 'registration/register.html', {'form': form})

def index(request):
    return render(request, 'blogs/index.html', {'posts': BlogPost.objects.select_related('owner').all()})

def post_detail(request, pk):
    return render(request, 'blogs/post_detail.html', {'post': get_object_or_404(BlogPost.objects.select_related('owner'), pk=pk)})

@login_required
def new_post(request):
    form = BlogPostForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.owner = request.user
        post.save()
        return redirect('blogs:post_detail', pk=post.pk)
    return render(request, 'blogs/new_post.html', {'form': form})

@login_required
def edit_post(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    # Authorize before constructing or validating the form, including on POST.
    if post.owner_id != request.user.pk:
        raise PermissionDenied('只有文章作者可以编辑这篇文章。')
    form = BlogPostForm(request.POST if request.method == 'POST' else None, instance=post)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blogs:post_detail', pk=post.pk)
    return render(request, 'blogs/edit_post.html', {'form': form, 'post': post})
