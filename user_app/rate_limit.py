"""認証・再設定系で共通利用する回数制限ヘルパー。"""

import hashlib
import hmac

from django.conf import settings
from django.core.cache import cache
from django.http import HttpRequest


def get_client_ip(request: HttpRequest) -> str:
    """接続元IPアドレスを返す（信頼済みプロキシ時のみX-Forwarded-Forを使用）。"""
    if getattr(settings, 'TRUST_X_FORWARDED_FOR', False):
        xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
        if xff:
            first_ip = xff.split(',', 1)[0].strip()
            if first_ip:
                return first_ip
    return request.META.get('REMOTE_ADDR', '') or 'unknown'


def _hash_key(scope: str, identifier: str) -> str:
    secret = str(getattr(settings, 'RATE_LIMIT_SECRET', settings.SECRET_KEY)).encode('utf-8')
    digest = hmac.new(secret, identifier.encode('utf-8'), hashlib.sha256).hexdigest()
    return f'rl:{scope}:{digest}'


def is_rate_limited(scope: str, identifier: str, limit: int) -> bool:
    """対象キーのカウントが上限以上に達しているかを返す。"""
    key = _hash_key(scope, identifier)
    return int(cache.get(key, 0)) >= limit


def record_failure(scope: str, identifier: str, window_seconds: int) -> int:
    """失敗回数を1増やし、加算後の回数を返す。"""
    key = _hash_key(scope, identifier)
    if cache.add(key, 1, timeout=window_seconds):
        return 1
    try:
        return int(cache.incr(key))
    except ValueError:
        cache.set(key, 1, timeout=window_seconds)
        return 1


def reset_limit(scope: str, identifier: str) -> None:
    """対象キーの失敗カウントをリセットする。"""
    cache.delete(_hash_key(scope, identifier))