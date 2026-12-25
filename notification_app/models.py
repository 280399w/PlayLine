"""通知アプリのデータモデル。"""

from django.conf import settings
from django.db import models


# 送信待ちジョブテーブル（内部設計書 7.17 表55）
class NotificationJob(models.Model):
    """非同期メール送信ジョブと再試行状態を管理するモデル。"""

    class Status(models.TextChoices):
        PENDING = "pending", "待機中"
        PROCESSING = "processing", "処理中"
        SENT = "sent", "送信成功"
        FAILED = "failed", "送信失敗"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="notification_jobs",
        verbose_name="宛先利用者",
    )
    event_key = models.CharField("イベント・宛先一意キー", max_length=255, unique=True)
    notice_type = models.CharField("通知種別", max_length=50)
    payload = models.JSONField("送信データ")
    status = models.CharField(
        "状態",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    attempt_count = models.IntegerField("試行回数", default=0)
    next_attempt_at = models.DateTimeField("次回実行時刻")
    locked_until = models.DateTimeField("ワーカーロック期限", null=True, blank=True)
    created_at = models.DateTimeField("作成時刻")

    class Meta:
        db_table = "notification_jobs"
        ordering = ["next_attempt_at", "id"]
        indexes = [
            models.Index(
                fields=["status", "next_attempt_at"],
                name="idx_notif_jobs_status_next",
            ),
        ]
        verbose_name = "送信待ちジョブ"
        verbose_name_plural = "送信待ちジョブ"

    def __str__(self) -> str:
        return f"{self.notice_type} ({self.status})"


# 通知送信履歴テーブル（内部設計書 7.10 表48）
class Notification(models.Model):
    """ジョブの最終送信結果を記録するモデル。"""

    class NoticeType(models.TextChoices):
        SCHEDULE = "schedule", "予定変更"
        RESULT = "result", "結果確定・訂正"
        STREAM = "stream", "配信開始"
        RESET = "reset", "再設定"
        SUSPENDED = "suspended", "アカウント停止"

    class Status(models.TextChoices):
        SENT = "sent", "送信成功"
        FAILED = "failed", "送信失敗"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="notifications",
        verbose_name="利用者",
    )
    tournament = models.ForeignKey(
        "tournament_app.Tournament",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name="大会",
    )
    match = models.ForeignKey(
        "match_app.Match",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notifications",
        verbose_name="試合",
    )
    notice_type = models.CharField(
        "通知種別",
        max_length=50,
        choices=NoticeType.choices,
    )
    content = models.TextField("本文概要")
    sent_at = models.DateTimeField("成功送信時刻", null=True, blank=True)
    status = models.CharField("状態", max_length=20, choices=Status.choices)
    job = models.OneToOneField(
        NotificationJob,
        on_delete=models.PROTECT,
        related_name="notification",
        verbose_name="送信ジョブ",
    )

    class Meta:
        db_table = "notifications"
        ordering = ["-id"]
        verbose_name = "通知送信履歴"
        verbose_name_plural = "通知送信履歴"

    def __str__(self) -> str:
        return f"{self.notice_type} ({self.status})"