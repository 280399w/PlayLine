"""観戦者向けアプリのデータモデル。"""

from django.conf import settings
from django.db import models


# お気に入り選手テーブル（内部設計書 7.9 表47）
class FavoritePlayer(models.Model):
    """利用者のお気に入り選手登録を管理するモデル。"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="favorite_players",
        verbose_name="利用者",
    )
    player = models.ForeignKey(
        "user_app.Player",
        on_delete=models.PROTECT,
        related_name="favorited_by",
        verbose_name="選手",
    )
    registered_at = models.DateTimeField("登録時刻")

    class Meta:
        db_table = "favorite_players"
        ordering = ["-registered_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "player"],
                name="uq_fav_players_user_player",
            ),
        ]
        indexes = [
            models.Index(
                fields=["player", "user"],
                name="idx_fav_players_player_user",
            ),
        ]
        verbose_name = "お気に入り選手"
        verbose_name_plural = "お気に入り選手"

    def __str__(self) -> str:
        return f"user={self.user_id} player={self.player_id}"