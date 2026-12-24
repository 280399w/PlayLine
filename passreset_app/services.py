"""パスワード再設定業務処理サービス。"""

from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.http import HttpRequest
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from user_app.rate_limit import (
    get_client_ip,
    is_rate_limited,
    record_failure,
)

User = get_user_model()

RESET_REQUEST_IP_LIMIT = 10
RESET_REQUEST_EMAIL_IP_LIMIT = 3
RESET_CONFIRM_IP_LIMIT = 10
RESET_WINDOW_SECONDS = 900  # 15分


class TooManyResetAttemptsError(Exception):
    """再設定申請・確定の試行回数上限超過（429相当）。"""


class InvalidResetTokenError(Exception):
    """再設定リンクの無効・期限切れ・使用済み（400相当）。"""


def _build_reset_url(user: Any) -> str:
    """Hostヘッダに依存せず settings.SITE_URL で再設定URLを組み立てる。"""
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    path = reverse(
        'passreset_app:confirm',
        kwargs={'uidb64': uidb64, 'token': token},
    )
    site_url = str(getattr(settings, 'SITE_URL', 'http://127.0.0.1:8000')).rstrip('/')
    return f'{site_url}{path}'


def request_password_reset(request: HttpRequest, *, email: str) -> None:
    """回数制限を確認し、該当する有効ユーザーにのみ再設定メールを送信する。"""
    client_ip = get_client_ip(request)
    ip_identifier = f'ip:{client_ip}'
    pair_identifier = f'pair:{client_ip}:{email}'

    if is_rate_limited(
        'passreset_ip', ip_identifier, RESET_REQUEST_IP_LIMIT
    ) or is_rate_limited(
        'passreset_email_ip', pair_identifier, RESET_REQUEST_EMAIL_IP_LIMIT
    ):
        raise TooManyResetAttemptsError(
            '再設定メールの送信回数が上限に達しました。しばらく時間をおいてから再度お試しください。'
        )

    # 登録有無を推測されないよう、未登録メールアドレスでも同じようにカウントする
    record_failure('passreset_ip', ip_identifier, RESET_WINDOW_SECONDS)
    record_failure('passreset_email_ip', pair_identifier, RESET_WINDOW_SECONDS)

    user = User.objects.filter(email=email, is_active=True).first()
    if user is None or not user.has_usable_password():
        return

    reset_url = _build_reset_url(user)
    subject = '【Play Line】パスワード再設定のご案内'
    message = (
        f'{user.last_name} {user.first_name} 様\n\n'
        'Play Line のパスワード再設定リクエストを受け付けました。\n'
        '以下のURLにアクセスし、新しいパスワードを設定してください。\n\n'
        f'{reset_url}\n\n'
        '※このリンクは一定時間経過後、またはパスワード変更後に無効になります。\n'
        '※お心当たりがない場合は、このメールを破棄してください。\n'
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@example.com'),
        recipient_list=[user.email],
        fail_silently=False,
    )


def get_valid_user_for_token(uidb64: str, token: str) -> Any | None:
    """uidb64 とトークンを検証し、有効なユーザーを返す。無効なら None。"""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.filter(pk=uid, is_active=True).first()
    except (TypeError, ValueError, OverflowError, ValidationError):
        return None

    if user is None or not default_token_generator.check_token(user, token):
        return None
    return user


def handle_invalid_token_attempt(request: HttpRequest) -> None:
    """無効トークンでのPOSTを記録し、上限超過時は例外を送出する。"""
    client_ip = get_client_ip(request)
    ip_identifier = f'ip:{client_ip}'
    if is_rate_limited(
        'passreset_confirm_ip', ip_identifier, RESET_CONFIRM_IP_LIMIT
    ):
        raise TooManyResetAttemptsError(
            '操作回数が上限に達しました。しばらく時間をおいてから再度お試しください。'
        )
    record_failure('passreset_confirm_ip', ip_identifier, RESET_WINDOW_SECONDS)


def reset_password_with_token(
    request: HttpRequest,
    *,
    uidb64: str,
    token: str,
    new_password: str,
) -> Any:
    """トークン検証後にパスワードを更新する（既存セッション・トークンも自動失効）。"""
    client_ip = get_client_ip(request)
    ip_identifier = f'ip:{client_ip}'
    if is_rate_limited(
        'passreset_confirm_ip', ip_identifier, RESET_CONFIRM_IP_LIMIT
    ):
        raise TooManyResetAttemptsError(
            '操作回数が上限に達しました。しばらく時間をおいてから再度お試しください。'
        )

    user = get_valid_user_for_token(uidb64, token)
    if user is None:
        record_failure('passreset_confirm_ip', ip_identifier, RESET_WINDOW_SECONDS)
        raise InvalidResetTokenError(
            'このリンクは無効か、有効期限が切れています。再度申請してください。'
        )

    user.set_password(new_password)
    user.save(update_fields=['password'])

    # 同一アカウントでログイン中のままならセッションも即破棄する
    if request.user.is_authenticated and request.user.pk == user.pk:
        auth_logout(request)

    return user