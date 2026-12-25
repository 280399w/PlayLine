"""アカウントアプリのデータモデル。"""

from typing import Any

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager["User"]):
    """メールアドレスで認証する利用者マネージャ。"""

    @classmethod
    def normalize_email(cls, email: str | None) -> str:
        """前後空白を除去し全体を小文字化する。"""
        return (email or "").strip().lower()

    def create_user(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        """一般利用者を作成する。"""
        normalized_email = self.normalize_email(email)
        if not normalized_email:
            raise ValueError("メールアドレスは必須です。")
        user = self.model(email=normalized_email, **extra_fields)
        if password is None:
            user.set_unusable_password()
        else:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> "User":
        """システム管理者を作成する。"""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("管理者は is_staff=True である必要があります。")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("管理者は is_superuser=True である必要があります。")

        return self.create_user(email, password, **extra_fields)


# 利用者テーブル（内部設計書 7.2 表40）
class User(AbstractBaseUser, PermissionsMixin):
    """認証に用いる利用者モデル。"""

    last_name = models.CharField("姓", max_length=50)
    first_name = models.CharField("名", max_length=50)
    email = models.CharField("メールアドレス", max_length=254, unique=True)
    password = models.CharField("パスワード", max_length=255)
    registered_date = models.DateField("登録日", default=timezone.localdate)
    is_active = models.BooleanField("有効フラグ", default=True)
    is_staff = models.BooleanField("管理画面権限", default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["last_name", "first_name"]

    class Meta:
        db_table = "users"
        ordering = ["id"]
        verbose_name = "利用者"
        verbose_name_plural = "利用者"

    def __str__(self) -> str:
        return self.email

# 選手テーブル
class Player(models.Model):
    class AvatarColor(models.TextChoices):
        BLUE = "blue", "青"
        GREEN = "green", "緑"
        ORANGE = "orange", "オレンジ"
        PURPLE = "purple", "紫"

    player_name = models.CharField("プレイヤー名", max_length=50)
    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="player",
        verbose_name="利用者",
    )
    profile = models.TextField("プロフィール", null=True, blank=True)
    avatar_color = models.CharField(
        "アバターの色",
        max_length=20,
        choices=AvatarColor.choices,
        default=AvatarColor.BLUE,
    )

    class Meta:
        db_table = "players"
        ordering = ["id"]
        verbose_name = "選手"
        verbose_name_plural = "選手"

    def __str__(self) -> str:
        return f"#{self.pk} {self.player_name}"


# 回数制限テーブル（内部設計書 7.21 表59）
class RateLimit(models.Model):
    """認証・更新系の固定時間窓レート制限を管理するモデル。"""

    key_hash = models.CharField("HMACキー", max_length=64, primary_key=True)
    request_count = models.IntegerField("要求回数", default=0)
    window_started_at = models.DateTimeField("時間窓開始時刻")
    blocked_until = models.DateTimeField("停止期限", null=True, blank=True)
    updated_at = models.DateTimeField("最終更新時刻", auto_now=True)

    class Meta:
        db_table = "rate_limits"
        ordering = ["key_hash"]
        verbose_name = "回数制限"
        verbose_name_plural = "回数制限"

    def __str__(self) -> str:
        return self.key_hash