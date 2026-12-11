from django.conf import settings


def blog_profile(request):
    return {'blog_author': settings.BLOG_AUTHOR, 'blog_bio': settings.BLOG_BIO}
