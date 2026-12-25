"""パスワード再設定アプリのデータモデル。"""

from django.conf import settings
from django.db import models


# 再設定要求テーブル（内部設計書 7.16 表54）
class PasswordResetRequest(models.Model):
    """パスワード再設定リンクの消費・失効を管理するモデル。"""

    id = models.CharField("要求ID", max_length=36, primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="password_reset_requests",
        verbose_name="利用者",
    )
    token_hash = models.CharField("トークンダイジェスト", max_length=64)
    created_at = models.DateTimeField("発行日時")
    expires_at = models.DateTimeField("有効期限")
    used_at = models.DateTimeField("消費日時", null=True, blank=True)
    invalidated_at = models.DateTimeField("失効日時", null=True, blank=True)

    class Meta:
        db_table = "password_reset_requests"
        ordering = ["-created_at"]
        verbose_name = "パスワード再設定要求"
        verbose_name_plural = "パスワード再設定要求"

    def __str__(self) -> str:
        return f"{self.id} ({self.user_id})"