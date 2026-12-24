"""ログインフォーム。"""

from django import forms

from user_app.validators import MAX_EMAIL_LENGTH, normalize_and_validate_email


class LoginForm(forms.Form):
    """メールアドレス・パスワードによるログインフォーム。"""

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
        strip=False,  # 前後空白を含むパスワードをそのまま照合する
        error_messages={
            'required': 'パスワードを入力してください。',
            'max_length': 'パスワードは256文字以内で入力してください。',
        },
        widget=forms.PasswordInput(
            attrs={'class': 'field-input', 'autocomplete': 'current-password'}
        ),
    )

    def clean_email(self) -> str:
        return normalize_and_validate_email(self.cleaned_data.get('email'))