"""トーナメント・試合管理アプリのデータモデル。"""

from django.conf import settings
from django.db import models


# トーナメント表テーブル（内部設計書 7.6 表44）
class Bracket(models.Model):
    """1大会につき1つ確定する対戦表。"""

    tournament = models.OneToOneField(
        "tournament_app.Tournament",
        on_delete=models.PROTECT,
        related_name="bracket",
        verbose_name="大会",
    )
    created_at = models.DateTimeField("確定時刻")
    generation_hash = models.CharField("確定対象一覧ハッシュ", max_length=64)

    class Meta:
        db_table = "brackets"
        ordering = ["id"]
        verbose_name = "トーナメント表"
        verbose_name_plural = "トーナメント表"

    def __str__(self) -> str:
        return f"bracket(tournament={self.tournament_id})"


# 試合テーブル（内部設計書 7.7 表45）
class Match(models.Model):
    """個別試合・配信状態・次試合への接続を管理するモデル。"""

    class Status(models.TextChoices):
        PENDING = "pending", "未開始"
        RUNNING = "running", "進行中"
        APPROVAL_PENDING = "approval_pending", "結果承認待ち"
        REVISION_REQUESTED = "revision_requested", "修正依頼中"
        FINISHED = "finished", "終了"
        BYE = "bye", "不戦勝"
        CANCELED = "canceled", "中止"

    class StreamStatus(models.TextChoices):
        OFFLINE = "offline", "未配信"
        LIVE = "live", "配信中"
        ENDED = "ended", "配信終了"

    bracket = models.ForeignKey(
        Bracket,
        on_delete=models.PROTECT,
        related_name="matches",
        verbose_name="トーナメント表",
    )
    round_number = models.IntegerField("ラウンド番号")
    match_number = models.IntegerField("試合番号")
    status = models.CharField(
        "試合状態",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    stream_status = models.CharField(
        "配信状態",
        max_length=20,
        choices=StreamStatus.choices,
        default=StreamStatus.OFFLINE,
    )
    reported_by = models.ForeignKey(
        "user_app.Player",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reported_matches",
        verbose_name="報告選手",
    )
    revision_reason = models.TextField("修正依頼理由", null=True, blank=True)
    stream_url = models.CharField("試合配信URL", max_length=500, null=True, blank=True)
    archive_url = models.CharField(
        "外部アーカイブURL",
        max_length=500,
        null=True,
        blank=True,
    )
    scheduled_time = models.DateTimeField("予定時刻", null=True, blank=True)
    completed_at = models.DateTimeField("終了時刻", null=True, blank=True)
    next_match = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="previous_matches",
        verbose_name="次試合",
    )
    next_position = models.IntegerField("次枠番号", null=True, blank=True)
    version = models.IntegerField("更新番号", default=1)
    advanced_version = models.IntegerField("反映済み結果version", null=True, blank=True)

    class Meta:
        db_table = "matches"
        ordering = ["round_number", "match_number", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["bracket", "round_number", "match_number"],
                name="uq_matches_bracket_round_num",
            ),
        ]
        indexes = [
            models.Index(
                fields=["bracket", "status", "scheduled_time"],
                name="idx_matches_bracket_status_t",
            ),
        ]
        verbose_name = "試合"
        verbose_name_plural = "試合"

    def __str__(self) -> str:
        return f"R{self.round_number}-M{self.match_number} (bracket={self.bracket_id})"


# 試合競技者テーブル（内部設計書 7.8 表46）
class MatchParticipant(models.Model):
    """試合の出場枠・得点・承認状態を管理するモデル。"""

    class Result(models.TextChoices):
        PENDING = "pending", "未確定"
        WIN = "win", "勝"
        LOSS = "loss", "敗"
        DRAW = "draw", "引分"

    match = models.ForeignKey(
        Match,
        on_delete=models.PROTECT,
        related_name="participants",
        verbose_name="試合",
    )
    player = models.ForeignKey(
        "user_app.Player",
        on_delete=models.PROTECT,
        related_name="match_participations",
        verbose_name="選手",
    )
    position_num = models.IntegerField("枠番号")
    score = models.IntegerField("得点", default=0)
    result = models.CharField(
        "勝敗",
        max_length=20,
        choices=Result.choices,
        default=Result.PENDING,
    )
    is_approved = models.BooleanField("承認済み", default=False)
    approved_at = models.DateTimeField("承認時刻", null=True, blank=True)

    class Meta:
        db_table = "match_participants"
        ordering = ["match_id", "position_num"]
        constraints = [
            models.UniqueConstraint(
                fields=["match", "player"],
                name="uq_match_part_match_player",
            ),
            models.UniqueConstraint(
                fields=["match", "position_num"],
                name="uq_match_part_match_pos",
            ),
        ]
        verbose_name = "試合競技者"
        verbose_name_plural = "試合競技者"

    def __str__(self) -> str:
        return f"match={self.match_id} pos={self.position_num} player={self.player_id}"


# 結果変更履歴テーブル（内部設計書 7.20 表58）
class MatchResultLog(models.Model):
    """試合結果の報告・承認・訂正・中止等の監査履歴。"""

    class Action(models.TextChoices):
        REPORT = "report", "報告"
        APPROVE = "approve", "承認"
        REJECT = "reject", "修正依頼"
        CORRECT = "correct", "訂正"
        CANCEL = "cancel", "中止"
        REOPEN = "reopen", "再開準備"

    match = models.ForeignKey(
        Match,
        on_delete=models.PROTECT,
        related_name="result_logs",
        verbose_name="試合",
    )
    operated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="match_result_logs",
        verbose_name="操作者",
    )
    action = models.CharField("操作種別", max_length=30, choices=Action.choices)
    before_data = models.JSONField("変更前データ")
    after_data = models.JSONField("変更後データ")
    reason = models.TextField("理由", null=True, blank=True)
    operated_at = models.DateTimeField("操作時刻")

    class Meta:
        db_table = "match_result_logs"
        ordering = ["operated_at", "id"]
        indexes = [
            models.Index(
                fields=["match", "operated_at"],
                name="idx_match_result_logs_m_at",
            ),
        ]
        verbose_name = "結果変更履歴"
        verbose_name_plural = "結果変更履歴"

    def __str__(self) -> str:
        return f"match={self.match_id} {self.action}"