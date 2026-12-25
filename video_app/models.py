from django.conf import settings
"""短尺動画アプリのデータモデル。"""

from django.db import models


# 短尺動画テーブル（内部設計書 7.12 表50）
class Video(models.Model):
    """サイト内再生する短尺動画を管理するモデル。"""

    class Genre(models.TextChoices):
        HIGHLIGHT = "highlight", "ハイライト"
        GUIDE = "guide", "攻略解説"
        PROFILE = "profile", "選手紹介"

    title = models.CharField("動画タイトル", max_length=200)
    genre = models.CharField("ジャンル", max_length=30, choices=Genre.choices)
    duration_seconds = models.IntegerField("再生時間（秒）")
    video_url = models.CharField("動画保存キー", max_length=500)
    thumbnail_url = models.CharField(
        "サムネイル保存キー",
        max_length=500,
        null=True,
        blank=True,
    )
    tournament = models.ForeignKey(
        "tournament_app.Tournament",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="videos",
        verbose_name="大会",
    )
    is_published = models.BooleanField("公開フラグ", default=False)
    published_at = models.DateTimeField("公開予定日時")

    class Meta:
        db_table = "videos"
        ordering = ["-published_at", "-id"]
        indexes = [
            models.Index(
                fields=["is_published", "genre", "published_at", "id"],
                name="idx_videos_pub_genre_at",
            ),
        ]
        verbose_name = "短尺動画"
        verbose_name_plural = "短尺動画"

    def __str__(self) -> str:
        return self.title

class SavedVideo(models.Model):
    """利用者が保存した動画（いいね）。"""

    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="saved_videos")
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name="saves")
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "saved_videos"
        constraints = [models.UniqueConstraint(fields=["user", "video"],
                                               name="saved_video_unique")]
