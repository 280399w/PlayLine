"""パスワード再設定フォーム。"""

from typing import Any

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from user_app.validators import MAX_EMAIL_LENGTH, normalize_and_validate_email


class PasswordResetRequestForm(forms.Form):
    """再設定メール送信申請フォーム。"""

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

    def clean_email(self) -> str:
        return normalize_and_validate_email(self.cleaned_data.get('email'))


class PasswordResetConfirmForm(forms.Form):
    """新しいパスワードの設定フォーム。"""

    new_password = forms.CharField(
        label='新しいパスワード',
        min_length=12,
        max_length=256,
        strip=False,  # 前後空白をそのまま保持する
        error_messages={
            'required': '新しいパスワードを入力してください。',
            'min_length': 'パスワードは12文字以上で入力してください。',
            'max_length': 'パスワードは256文字以内で入力してください。',
        },
        widget=forms.PasswordInput(
            attrs={'class': 'field-input', 'autocomplete': 'new-password'}
        ),
    )
    new_password_confirm = forms.CharField(
        label='確認用パスワード',
        max_length=256,
        strip=False,
        error_messages={
            'required': '確認用パスワードを入力してください。',
            'max_length': 'パスワードは256文字以内で入力してください。',
        },
        widget=forms.PasswordInput(
            attrs={'class': 'field-input', 'autocomplete': 'new-password'}
        ),
    )

    def __init__(self, user: Any, *args: Any, **kwargs: Any) -> None:
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_new_password(self) -> str:
        password = self.cleaned_data.get('new_password', '')
        if password:
            try:
                validate_password(password, user=self.user)
            except ValidationError as exc:
                raise forms.ValidationError(list(exc.messages))
        return password

    def clean(self) -> dict[str, Any]:
        cleaned_data = super().clean()
        password = cleaned_data.get('new_password')
        confirm = cleaned_data.get('new_password_confirm')
        if password and confirm and password != confirm:
            self.add_error('new_password_confirm', '確認用パスワードが一致しません。')
        return cleaned_data