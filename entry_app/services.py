from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from tournament_app.models import Tournament
from user_app.models import Player

from .models import CheckinLog, Entry


@transaction.atomic
def register_entry(*, user, tournament_id: int) -> None:
    """大会行をロックして定員超過と二重登録を防ぐ（M-09）。"""
    t = Tournament.objects.select_for_update().get(pk=tournament_id, is_public=True)
    now = timezone.now()
    if t.status != "scheduled" or not t.entry_start_date <= now < t.entry_end_date:
        raise ValidationError("現在は参加受付期間外です。")
    player = Player.objects.filter(user=user).first()
    if player is None:
        raise ValidationError("先にプロフィール編集でプレイヤー名を登録してください。")
    entry = Entry.objects.filter(tournament=t, player=player).first()
    if entry and entry.status == "confirmed":
        raise ValidationError("すでに参加登録しています。")
    if t.entries.filter(status="confirmed").count() >= t.max_participants:
        raise ValidationError("定員に達しています。")
    if entry:
        entry.status, entry.registered_at = "confirmed", now
        entry.version += 1
        entry.save()
    else:
        Entry.objects.create(tournament=t, player=player, registered_at=now,
                             status="confirmed", version=1)


def _check_version(entry, version: str) -> None:
    if version != str(entry.version):
        raise ValidationError("他の操作で更新されています。もう一度確認してください。")
    if entry.status != "confirmed" or entry.tournament.status in ("finished", "canceled"):
        raise ValidationError("この参加情報は変更できません。")


@transaction.atomic
def check_in(*, user, entry_id: int, version: str) -> int:
    """本人の当日受付（M-10）。"""
    entry = Entry.objects.select_for_update().get(pk=entry_id, player__user=user)
    _check_version(entry, version)
    t, now = entry.tournament, timezone.now()
    if not t.checkin_start_at <= now < t.checkin_end_at:
        raise ValidationError("当日受付の時間外です。")
    if entry.is_checked_in:
        raise ValidationError("すでに受付済みです。")
    entry.is_checked_in, entry.checked_in_at = True, now
    entry.version += 1
    entry.save()
    return t.pk


@transaction.atomic
def correct_check_in(*, user, entry_id: int, version: str, value: bool, reason: str) -> int:
    """主催者による受付の例外修正。履歴を追記する（M-10）。"""
    entry = Entry.objects.select_for_update().get(pk=entry_id, tournament__organizer=user)
    _check_version(entry, version)
    reason = reason.strip()
    if not reason:
        raise ValidationError("修正理由を入力してください。")
    if entry.is_checked_in == value:
        raise ValidationError("受付状態は変わりません。")
    now = timezone.now()
    CheckinLog.objects.create(entry=entry, operated_by=user, before_value=entry.is_checked_in,
                              after_value=value, reason=reason, operated_at=now)
    entry.is_checked_in, entry.checked_in_at = value, now if value else None
    entry.version += 1
    entry.save()
    return entry.tournament_id
