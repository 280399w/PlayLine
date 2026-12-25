"""料金プラン・契約・決済アプリのデータモデル。"""

from django.conf import settings
from django.db import models


# 料金プランマスタテーブル（内部設計書 7.13 表51）
class Plan(models.Model):
    """大会契約・配信掲載・月額広告非表示の料金マスタ。"""

    class PlanType(models.TextChoices):
        TOURNAMENT = "tournament", "大会人数別"
        FEATURED = "featured", "配信掲載"
        MONTHLY = "monthly", "月額広告非表示"

    name = models.CharField("プラン名", max_length=100)
    plan_type = models.CharField("プラン種別", max_length=30, choices=PlanType.choices)
    price = models.IntegerField("金額（円）")
    max_players = models.IntegerField("人数上限", null=True, blank=True)
    description = models.TextField("説明", null=True, blank=True)
    is_active = models.BooleanField("提供中フラグ", default=True)
    version = models.IntegerField("更新番号", default=1)

    class Meta:
        db_table = "plans"
        ordering = ["plan_type", "price", "id"]
        verbose_name = "料金プラン"
        verbose_name_plural = "料金プラン"

    def __str__(self) -> str:
        return f"{self.name} ({self.price}円)"


# 契約見積テーブル（内部設計書 7.18 表56）
class ContractQuote(models.Model):
    """サーバ計算済みの契約見積（15分有効）。"""

    class ContractType(models.TextChoices):
        TOURNAMENT = "tournament", "大会契約"
        MONTHLY = "monthly", "月額契約"

    id = models.CharField("見積ID", max_length=36, primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="contract_quotes",
        verbose_name="利用者",
    )
    tournament = models.ForeignKey(
        "tournament_app.Tournament",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="contract_quotes",
        verbose_name="大会",
    )
    contract_type = models.CharField(
        "契約種別",
        max_length=20,
        choices=ContractType.choices,
    )
    snapshot = models.JSONField("見積明細スナップショット")
    total_yen = models.IntegerField("合計金額（円）")
    expires_at = models.DateTimeField("有効期限")
    consumed_at = models.DateTimeField("申込使用時刻", null=True, blank=True)
    application_key = models.CharField(
        "申込キー",
        max_length=36,
        null=True,
        blank=True,
        unique=True,
    )

    class Meta:
        db_table = "contract_quotes"
        ordering = ["-expires_at"]
        verbose_name = "契約見積"
        verbose_name_plural = "契約見積"

    def __str__(self) -> str:
        return f"{self.id} ({self.total_yen}円)"


# 大会契約明細テーブル（内部設計書 7.14 表52）
class TournamentContract(models.Model):
    """大会単位の契約明細（人数別・配信掲載）。"""

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "未決済"
        PAID = "paid", "決済済み"
        CANCELED = "canceled", "取消"

    class Status(models.TextChoices):
        APPLIED = "applied", "申込済み"
        ACTIVE = "active", "利用中"
        ENDED = "ended", "終了"
        CANCELED = "canceled", "取消"

    tournament = models.ForeignKey(
        "tournament_app.Tournament",
        on_delete=models.PROTECT,
        related_name="contracts",
        verbose_name="大会",
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name="tournament_contracts",
        verbose_name="料金プラン",
    )
    price = models.IntegerField("契約時金額（円）")
    payment_status = models.CharField(
        "決済状態",
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
    )
    payment_method = models.CharField("決済方式", max_length=30, null=True, blank=True)
    transaction_id = models.CharField(
        "外部取引ID",
        max_length=255,
        null=True,
        blank=True,
    )
    contracted_at = models.DateTimeField("申込日時")
    payment_due_at = models.DateTimeField("支払期限", null=True, blank=True)
    application_key = models.CharField("申込キー", max_length=36)
    starts_at = models.DateTimeField("適用開始日時")
    expires_at = models.DateTimeField("適用終了日時")
    status = models.CharField(
        "契約状態",
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED,
    )
    applied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="applied_tournament_contracts",
        verbose_name="申込者",
    )
    version = models.IntegerField("更新番号", default=1)

    class Meta:
        db_table = "tournament_contracts"
        ordering = ["-contracted_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["application_key", "plan"],
                name="uq_tourn_contract_key_plan",
            ),
        ]
        verbose_name = "大会契約明細"
        verbose_name_plural = "大会契約明細"

    def __str__(self) -> str:
        return f"tournament={self.tournament_id} plan={self.plan_id} ({self.status})"


# アカウント月額契約テーブル（内部設計書 7.15 表53）
class UserSubscription(models.Model):
    """アカウント単位の月額広告非表示契約。"""

    class Status(models.TextChoices):
        APPLIED = "applied", "申込済み"
        ACTIVE = "active", "利用中"
        CANCELED = "canceled", "取消"
        EXPIRED = "expired", "期限切れ"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "未決済"
        PAID = "paid", "決済済み"
        CANCELED = "canceled", "取消"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="subscriptions",
        verbose_name="利用者",
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name="user_subscriptions",
        verbose_name="料金プラン",
    )
    price = models.IntegerField("契約時月額（円）")
    status = models.CharField(
        "契約状態",
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED,
    )
    payment_method = models.CharField("支払方式", max_length=30, null=True, blank=True)
    transaction_id = models.CharField(
        "外部取引ID",
        max_length=255,
        null=True,
        blank=True,
    )
    started_at = models.DateTimeField("適用開始日時")
    expires_at = models.DateTimeField("適用終了日時")
    payment_status = models.CharField(
        "決済状態",
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.UNPAID,
    )
    payment_due_at = models.DateTimeField("支払期限", null=True, blank=True)
    application_key = models.CharField("申込キー", max_length=36, unique=True)
    cancel_at_period_end = models.BooleanField("期間末解約予定", default=False)
    version = models.IntegerField("更新番号", default=1)

    class Meta:
        db_table = "user_subscriptions"
        ordering = ["-started_at", "id"]
        indexes = [
            models.Index(
                fields=["user", "status", "expires_at"],
                name="idx_user_subs_user_stat_exp",
            ),
        ]
        verbose_name = "アカウント月額契約"
        verbose_name_plural = "アカウント月額契約"

    def __str__(self) -> str:
        return f"user={self.user_id} ({self.status})"


# 決済イベントテーブル（内部設計書 7.19 表57）
class PaymentEvent(models.Model):
    """署名検証済みの外部決済Webhookイベント履歴。"""

    class EventType(models.TextChoices):
        PAID = "paid", "決済成功"
        FAILED = "failed", "決済失敗"
        CANCELED = "canceled", "取消"

    provider = models.CharField("決済サービス識別子", max_length=50)
    event_id = models.CharField("外部イベントID", max_length=255)
    application_key = models.CharField("申込キー", max_length=36)
    transaction_id = models.CharField("外部取引ID", max_length=255)
    amount_yen = models.IntegerField("確定金額（円）")
    currency = models.CharField("通貨コード", max_length=3, default="JPY")
    event_type = models.CharField(
        "イベント種別",
        max_length=30,
        choices=EventType.choices,
    )
    processed_at = models.DateTimeField("処理成功時刻", null=True, blank=True)
    received_at = models.DateTimeField("受信時刻")

    class Meta:
        db_table = "payment_events"
        ordering = ["-received_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "event_id"],
                name="uq_payment_events_prov_ev",
            ),
        ]
        indexes = [
            models.Index(
                fields=["application_key"],
                name="idx_payment_events_app_key",
            ),
        ]
        verbose_name = "決済イベント"
        verbose_name_plural = "決済イベント"

    def __str__(self) -> str:
        return f"{self.provider}:{self.event_id} ({self.event_type})"