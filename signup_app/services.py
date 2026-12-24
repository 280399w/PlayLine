"""新規ユーザー登録サービス（案A: users のみ作成）。"""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

User = get_user_model()


class EmailAlreadyExistsError(Exception):
    """メールアドレスが既に登録されている場合の例外（409相当）。"""


def register_user(
    *,
    last_name: str,
    first_name: str,
    email: str,
    password: str,
) -> int:
    """正規化済みメールアドレスで利用者を登録し、利用者IDを返す。"""
    if User.objects.filter(email=email).exists():
        raise EmailAlreadyExistsError('このメールアドレスは既に登録されています。')

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                email=email,
                password=password,
                last_name=last_name,
                first_name=first_name,
            )
    except IntegrityError as exc:
        raise EmailAlreadyExistsError('このメールアドレスは既に登録されています。') from exc

    return user.pk