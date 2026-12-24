"""メール正規化・カスタムパスワード検証器。"""

import re
from typing import Any

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.validators import EmailValidator

MAX_EMAIL_LENGTH = 254  # 既存 users.email VARCHAR(254) に合わせる
_email_validator = EmailValidator(allowlist=[])


def normalize_and_validate_email(raw_email: str | None) -> str:
    """前後空白（全角含む）を除去し、ASCII形式検証のうえ小文字化して返す。"""
    email = (raw_email or '').strip()
    if not email:
        raise ValidationError('メールアドレスを入力してください。')
    if len(email) > MAX_EMAIL_LENGTH:
        raise ValidationError(
            f'メールアドレスは{MAX_EMAIL_LENGTH}文字以内で入力してください。'
        )
    if not email.isascii() or any(ch.isspace() for ch in email):
        raise ValidationError('メールアドレスの形式が正しくありません。')

    _email_validator(email)

    domain = email.rsplit('@', 1)[1].lower()
    if domain == 'localhost' or domain.endswith('.localhost'):
        raise ValidationError('メールアドレスの形式が正しくありません。')

    return email.lower()


class PlayLinePasswordSimilarityValidator:
    """本人情報（4文字以上）を除いた残りが8文字未満または数字のみを拒否する。"""

    def validate(self, password: str, user: Any = None) -> None:
        if user is None:
            return

        candidates: list[str] = []
        email = getattr(user, 'email', '') or ''
        if email:
            candidates.append(email.split('@', 1)[0])
        for attr in ('last_name', 'first_name'):
            value = getattr(user, attr, '') or ''
            if value:
                candidates.append(value)

        # 案A: Player未登録や未保存ユーザーでも安全にスキップする
        if getattr(user, 'pk', None) is not None:
            try:
                player = getattr(user, 'player', None)
            except ObjectDoesNotExist:
                player = None
            if player is not None:
                player_name = getattr(player, 'player_name', '') or ''
                if player_name:
                    candidates.append(player_name)

        terms = sorted(
            {c for c in candidates if len(c) >= 4},
            key=len,
            reverse=True,
        )
        if not terms:
            return

        remaining = password
        for term in terms:
            remaining = re.sub(re.escape(term), '', remaining, flags=re.IGNORECASE)

        if len(remaining) < 8 or remaining.isdigit():
            raise ValidationError(
                '氏名・メールアドレス等と似た推測されやすいパスワードは使用できません。',
                code='password_too_similar_custom',
            )

    def get_help_text(self) -> str:
        return (
            '氏名・メールアドレス・プレイヤー名を除いた部分が8文字以上かつ'
            '数字のみにならないように設定してください。'
        )