"""ログイン・ログアウト業務処理サービス。"""

from typing import Any

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.http import HttpRequest
from django.utils.http import url_has_allowed_host_and_scheme

from user_app.rate_limit import (
    get_client_ip,
    is_rate_limited,
    record_failure,
    reset_limit,
)

LOGIN_EMAIL_IP_LIMIT = 5
LOGIN_IP_LIMIT = 20
LOGIN_WINDOW_SECONDS = 900  # 15分


class InvalidCredentialsError(Exception):
    """メールアドレスまたはパスワード不一致・無効アカウント（401相当）。"""


class TooManyLoginAttemptsError(Exception):
    """試行回数上限超過（429相当）。"""


def authenticate_and_login(
    request: HttpRequest,
    *,
    email: str,
    password: str,
) -> Any:
    """回数制限を確認したうえで認証し、成功時はセッションを再生成してログインする。"""
    client_ip = get_client_ip(request)
    ip_identifier = f'ip:{client_ip}'
    pair_identifier = f'pair:{client_ip}:{email}'

    if is_rate_limited('login_ip', ip_identifier, LOGIN_IP_LIMIT) or is_rate_limited(
        'login_email_ip', pair_identifier, LOGIN_EMAIL_IP_LIMIT
    ):
        raise TooManyLoginAttemptsError(
            'ログインの試行回数が上限に達しました。しばらく時間をおいてから再度お試しください。'
        )

    user = authenticate(request, username=email, password=password)
    if user is None:
        record_failure('login_ip', ip_identifier, LOGIN_WINDOW_SECONDS)
        record_failure('login_email_ip', pair_identifier, LOGIN_WINDOW_SECONDS)
        raise InvalidCredentialsError(
            'メールアドレスまたはパスワードが正しくありません。'
        )

    reset_limit('login_email_ip', pair_identifier)
    auth_login(request, user)
    return user


def logout_user(request: HttpRequest) -> None:
    """現在のセッションを破棄してログアウトする。"""
    auth_logout(request)


def get_safe_redirect_url(request: HttpRequest, raw_next: str | None) -> str:
    """同一ホストの安全なURLのみ許可し、不正または未指定時は既定の遷移先を返す。"""
    candidate = (raw_next or '').strip()
    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return settings.LOGIN_REDIRECT_URL