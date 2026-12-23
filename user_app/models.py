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
    email = models.CharField("メールアドレス", max_length=256, unique=True)
    password = models.CharField("パスワード", max_length=256)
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