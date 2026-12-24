"""新規ユーザー登録フォーム。"""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from user_app.validators import MAX_EMAIL_LENGTH, normalize_and_validate_email

User = get_user_model()


class SignupForm(forms.Form):
    """新規利用者登録フォーム（姓・名・メール・パスワード・確認用）。"""

    last_name = forms.CharField(
        label='姓',
        max_length=50,
        error_messages={
            'required': '姓を入力してください。',
            'max_length': '姓は50文字以内で入力してください。',
        },
        widget=forms.TextInput(attrs={'class': 'field-input', 'autocomplete': 'family-name'}),
    )
    first_name = forms.CharField(
        label='名',
        max_length=50,
        error_messages={
            'required': '名を入力してください。',
            'max_length': '名は50文字以内で入力してください。',
        },
        widget=forms.TextInput(attrs={'class': 'field-input', 'autocomplete': 'given-name'}),
    )
    email = forms.CharField(
        label='メールアドレス',
        max_length=MAX_EMAIL_LENGTH,
        strip=False,
        error_messages={
            'required': 'メールアドレスを入力してください。',
            'max_length': f'メールアドレスは{MAX_EMAIL_LENGTH}文字以内で入力してください。',
        },
        widget=forms.EmailInput(attrs={'class': 'field-input', 'autocomplete': 'email'}),
    )
    password = forms.CharField(
        label='パスワード',
        max_length=256,
        strip=False,  # 空白除去や切り捨てをしない
        error_messages={
            'required': 'パスワードを入力してください。',
            'max_length': 'パスワードは256文字以内で入力してください。',
        },
        widget=forms.PasswordInput(attrs={'class': 'field-input', 'autocomplete': 'new-password'}),
    )
    password_confirm = forms.CharField(
        label='確認用パスワード',
        max_length=256,
        strip=False,
        error_messages={
            'required': '確認用パスワードを入力してください。',
            'max_length': '確認用パスワードは256文字以内で入力してください。',
        },
        widget=forms.PasswordInput(attrs={'class': 'field-input', 'autocomplete': 'new-password'}),
    )

    def clean_email(self) -> str:
        return normalize_and_validate_email(self.cleaned_data.get('email'))

    def clean(self) -> dict:
        cleaned = super().clean()
        password = cleaned.get('password')
        password_confirm = cleaned.get('password_confirm')

        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', '確認用パスワードが一致しません。')

        if password:
            candidate = User(
                email=cleaned.get('email', ''),
                last_name=cleaned.get('last_name', ''),
                first_name=cleaned.get('first_name', ''),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as exc:
                self.add_error('password', exc)

        return cleaned