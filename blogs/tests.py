import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, SimpleTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from .models import BlogPost


class RegistrationTests(TestCase):
    def test_registration_creates_regular_user_who_can_sign_in(self):
        password = secrets.token_urlsafe(24)
        response = self.client.post(reverse('register'), {
            'username': 'NewWriter', 'email': 'writer@example.com',
            'password1': password, 'password2': password, 'is_staff': '1',
        }, follow=True)
        self.assertContains(response, '账号已创建，请登录。')
        user = get_user_model().objects.get(username='NewWriter')
        self.assertEqual(user.email, 'writer@example.com')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.check_password(password))
        self.assertTrue(self.client.login(username=user.username, password=password))
        self.assertEqual(self.client.get(reverse('blogs:new_post')).status_code, 200)

    def test_invalid_registration_does_not_create_user(self):
        users = get_user_model().objects
        users.create_user(username='Taken')
        password = secrets.token_urlsafe(24)
        valid = {'username': 'NewWriter', 'email': 'writer@example.com',
                 'password1': password, 'password2': password}
        for field, value in [('username', 'Taken'), ('email', 'invalid'),
                             ('email', ''), ('password2', 'different')]:
            with self.subTest(field=field, value=value):
                response = self.client.post(reverse('register'), {**valid, field: value})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context['form'].errors)
        self.assertEqual(users.count(), 1)

    def test_registration_requires_csrf_token(self):
        response = Client(enforce_csrf_checks=True).post(reverse('register'), {})
        self.assertEqual(response.status_code, 403)

class BlogPermissionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.login_secret = secrets.token_urlsafe(24)
        cls.mina = get_user_model().objects.create_user('Mina', password=cls.login_secret)
        cls.kai = get_user_model().objects.create_user('Kai', password=secrets.token_urlsafe(24))
        cls.post = BlogPost.objects.create(title='第一篇文章', text='公开正文\n学习 Python', owner=cls.mina)

    @override_settings(BLOG_AUTHOR='小林', BLOG_BIO='这是用于验收的个人简介。')
    def test_anonymous_can_read_home_and_full_post(self):
        home = self.client.get(reverse('blogs:index'))
        self.assertContains(home, '小林')
        self.assertContains(home, '这是用于验收的个人简介。')
        self.assertContains(home, self.post.title)
        self.assertContains(home, timezone.localtime(self.post.date_added).strftime('%Y-%m-%d'))
        detail = self.client.get(reverse('blogs:post_detail', args=[self.post.pk]))
        self.assertContains(detail, '公开正文')

    def test_home_lists_all_posts_newest_first(self):
        newer = BlogPost.objects.create(title='第二篇', text='第二篇正文', owner=self.kai)
        response = self.client.get(reverse('blogs:index'))
        self.assertEqual(list(response.context['posts']), [newer, self.post])

    def test_guest_new_get_and_post_require_login(self):
        for method in ['get', 'post']:
            with self.subTest(method=method):
                response = getattr(self.client, method)(reverse('blogs:new_post'), {'title': '恶意', 'text': '未登录'})
                self.assertEqual(response.status_code, 302)
                self.assertIn('/accounts/login/?next=', response.url)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_guest_edit_get_and_post_require_login(self):
        url = reverse('blogs:edit_post', args=[self.post.pk])
        for method in ['get', 'post']:
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, {'title': '恶意', 'text': '未登录'})
                self.assertEqual(response.status_code, 302)
                self.assertIn('/accounts/login/?next=', response.url)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '第一篇文章')

    def test_authenticated_create_assigns_owner_and_ignores_forgery(self):
        self.client.force_login(self.mina)
        response = self.client.post(reverse('blogs:new_post'), {'title': '新文章', 'text': '正文', 'owner': self.kai.pk})
        created = BlogPost.objects.get(title='新文章')
        self.assertRedirects(response, reverse('blogs:post_detail', args=[created.pk]))
        self.assertEqual(created.owner_id, self.mina.pk)
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertIsNotNone(created.date_added)

    def test_owner_edit_prefills_form_and_updates_same_record(self):
        self.client.force_login(self.mina)
        url = reverse('blogs:edit_post', args=[self.post.pk])
        response = self.client.get(url)
        self.assertContains(response, self.post.title)
        self.assertContains(response, '公开正文')
        original_id, original_date = self.post.pk, self.post.date_added
        response = self.client.post(url, {'title': '作者已修改标题', 'text': '修改正文', 'owner': self.kai.pk})
        self.assertRedirects(response, reverse('blogs:post_detail', args=[original_id]))
        self.post.refresh_from_db()
        self.assertEqual((self.post.pk, self.post.title, self.post.text), (original_id, '作者已修改标题', '修改正文'))
        self.assertEqual(self.post.owner_id, self.mina.pk)
        self.assertEqual(self.post.date_added, original_date)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_other_account_get_and_post_denied_before_form_processing(self):
        self.client.force_login(self.kai)
        url = reverse('blogs:edit_post', args=[self.post.pk])
        with patch('blogs.views.BlogPostForm') as form:
            for method in ['get', 'post']:
                with self.subTest(method=method):
                    response = getattr(self.client, method)(url, {'title': 'Kai 改写', 'text': '恶意', 'owner': self.kai.pk})
                    self.assertEqual(response.status_code, 403)
            form.assert_not_called()
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '第一篇文章')
        self.assertEqual(self.post.owner_id, self.mina.pk)

    def test_invalid_form_does_not_create_or_destroy_saved_data(self):
        self.client.force_login(self.mina)
        for url in [reverse('blogs:new_post'), reverse('blogs:edit_post', args=[self.post.pk])]:
            response = self.client.post(url, {'title': '', 'text': ''})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context['form'].errors)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, '第一篇文章')
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_missing_post_is_404(self):
        self.assertEqual(self.client.get(reverse('blogs:post_detail', args=[999999])).status_code, 404)
        self.client.force_login(self.mina)
        self.assertEqual(self.client.get(reverse('blogs:edit_post', args=[999999])).status_code, 404)

    def test_login_and_post_logout_flow(self):
        response = self.client.post(reverse('login'), {'username': 'Mina', 'password': self.login_secret})
        self.assertRedirects(response, reverse('blogs:index'))
        self.assertEqual(self.client.get(reverse('blogs:new_post')).status_code, 200)
        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get(reverse('blogs:new_post')).status_code, 302)

    def test_csrf_required_for_mutation(self):
        from django.test import Client
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.mina)
        response = csrf_client.post(reverse('blogs:new_post'), {'title': '缺少令牌', 'text': '正文'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(BlogPost.objects.count(), 1)

class DiskPersistenceTests(SimpleTestCase):
    def test_post_and_owner_survive_independent_process_reload(self):
        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(prefix='reference-blog-test-') as directory:
            env = dict(os.environ, BLOG_DB_PATH=str(Path(directory) / 'persistence.sqlite3'), PYTHONIOENCODING='utf-8')
            def run(*args):
                return subprocess.run([sys.executable, str(root / 'manage.py'), *args], cwd=root, env=env,
                                      check=True, capture_output=True, text=True, encoding='utf-8', timeout=60)
            run('migrate', '--noinput', '--verbosity', '0')
            run('shell', '-c', "from django.contrib.auth import get_user_model; from blogs.models import BlogPost; u=get_user_model().objects.create_user('PersistentMina'); BlogPost.objects.create(title='持久化标题',text='持久化正文',owner=u)")
            result = run('shell', '-c', "import json; from blogs.models import BlogPost; p=BlogPost.objects.select_related('owner').get(); print(json.dumps({'id':p.pk,'title':p.title,'text':p.text,'owner':p.owner.username,'dated':bool(p.date_added)}))")
            data = json.loads(result.stdout.strip().splitlines()[-1])
            self.assertEqual(data, {'id': 1, 'title': '持久化标题', 'text': '持久化正文', 'owner': 'PersistentMina', 'dated': True})
