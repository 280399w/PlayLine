"""大会管理アプリのデータモデル。"""

from django.conf import settings
from django.db import models


# 大会テーブル（内部設計書 7.4 表42）
class Tournament(models.Model):
    """大会情報を管理するモデル。"""

    class FormatType(models.TextChoices):
        SINGLE = "single", "シングルエリミネーション"
        ROUND_ROBIN = "round_robin", "総当たり"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "開催予定"
        RUNNING = "running", "進行中"
        FINISHED = "finished", "終了"
        CANCELED = "canceled", "中止"

    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="organized_tournaments",
        verbose_name="主催者",
    )
    title = models.CharField("大会名", max_length=200)
    game_title = models.CharField("対象ゲーム", max_length=100)
    event_date = models.DateTimeField("開始日時")
    event_end_date = models.DateTimeField("終了予定日時", null=True, blank=True)
    venue = models.CharField("会場名またはURL", max_length=200)
    max_participants = models.IntegerField("定員")
    format_type = models.CharField(
        "開催方式",
        max_length=30,
        choices=FormatType.choices,
    )
    entry_start_date = models.DateTimeField("参加受付開始")
    entry_end_date = models.DateTimeField("参加受付終了")
    is_public = models.BooleanField("公開フラグ", default=False)
    entry_conditions = models.TextField("参加条件")
    rules = models.TextField("ルール")
    status = models.CharField(
        "開催状態",
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )
    stream_url = models.CharField("大会配信URL", max_length=500, null=True, blank=True)
    archive_url = models.CharField(
        "外部全編アーカイブ",
        max_length=500,
        null=True,
        blank=True,
    )
    checkin_start_at = models.DateTimeField("当日受付開始")
    checkin_end_at = models.DateTimeField("当日受付終了")
    version = models.IntegerField("更新番号", default=1)

    class Meta:
        db_table = "tournaments"
        ordering = ["event_date", "id"]
        indexes = [
            models.Index(
                fields=["is_public", "status", "event_date", "id"],
                name="idx_tourn_public_search",
            ),
            models.Index(
                fields=["organizer", "event_date"],
                name="idx_tourn_organizer_date",
            ),
        ]
        verbose_name = "大会"
        verbose_name_plural = "大会"

    def __str__(self) -> str:
        return self.title