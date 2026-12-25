"""大会参加・受付アプリのデータモデル。"""

from django.conf import settings
from django.db import models


# 大会参加テーブル（内部設計書 7.5 表43）
class Entry(models.Model):
    """選手の大会参加・当日受付状態を管理するモデル。"""

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "参加確定"
        CANCELED = "canceled", "キャンセル"

    tournament = models.ForeignKey(
        "tournament_app.Tournament",
        on_delete=models.PROTECT,
        related_name="entries",
        verbose_name="大会",
    )
    player = models.ForeignKey(
        "user_app.Player",
        on_delete=models.PROTECT,
        related_name="entries",
        verbose_name="選手",
    )
    registered_at = models.DateTimeField("登録時刻")
    status = models.CharField(
        "参加状態",
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    is_checked_in = models.BooleanField("当日受付済み", default=False)
    checked_in_at = models.DateTimeField("受付時刻", null=True, blank=True)
    is_featured = models.BooleanField("注目選手", default=False)
    final_rank = models.IntegerField("最終順位", null=True, blank=True)
    version = models.IntegerField("更新番号", default=1)

    class Meta:
        db_table = "entries"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["tournament", "player"],
                name="uq_entries_tournament_player",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tournament", "status", "is_checked_in"],
                name="idx_entries_tourn_status_ck",
            ),
        ]
        verbose_name = "大会参加"
        verbose_name_plural = "大会参加"

    def __str__(self) -> str:
        return f"tournament={self.tournament_id} player={self.player_id}"


# 主催者の受付修正履歴テーブル（内部設計書 7.11 表49）
class CheckinLog(models.Model):
    """主催者による受付状態の例外修正履歴。"""

    entry = models.ForeignKey(
        Entry,
        on_delete=models.PROTECT,
        related_name="checkin_logs",
        verbose_name="大会参加",
    )
    operated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="checkin_logs",
        verbose_name="修正主催者",
    )
    before_value = models.BooleanField("変更前")
    after_value = models.BooleanField("変更後")
    reason = models.TextField("修正理由")
    operated_at = models.DateTimeField("操作時刻")

    class Meta:
        db_table = "checkin_logs"
        ordering = ["operated_at", "id"]
        indexes = [
            models.Index(
                fields=["entry", "operated_at"],
                name="idx_checkin_logs_entry_at",
            ),
        ]
        verbose_name = "受付修正履歴"
        verbose_name_plural = "受付修正履歴"

    def __str__(self) -> str:
        return f"entry={self.entry_id} ({self.before_value}->{self.after_value})"