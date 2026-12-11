from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import BlogPost


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(
        label='邮箱',
        max_length=254,
        widget=forms.EmailInput(attrs={'autocomplete': 'email', 'placeholder': 'name@example.com'}),
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = '用户名'
        self.fields['username'].help_text = ''
        self.fields['username'].widget.attrs['placeholder'] = '输入用户名'
        self.fields['password1'].label = '密码'
        self.fields['password1'].help_text = '至少 8 个字符，避免常见密码或纯数字。'
        self.fields['password1'].widget.attrs['placeholder'] = '设置密码'
        self.fields['password2'].label = '确认密码'
        self.fields['password2'].help_text = ''
        self.fields['password2'].widget.attrs['placeholder'] = '再次输入密码'

class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        widgets = {'text': forms.Textarea(attrs={'rows': 12})}
