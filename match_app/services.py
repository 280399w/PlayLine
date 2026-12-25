import hashlib
import random
from itertools import combinations

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from notification_app.services import enqueue
from tournament_app.models import Tournament

from .models import Bracket, Match, MatchParticipant, MatchResultLog


def _require(ok, message):
    if not ok:
        raise ValidationError(message)


def _new_match(bracket, round_number, number, players=(), **kwargs):
    match = Match.objects.create(bracket=bracket, round_number=round_number,
                                 match_number=number, **kwargs)
    for position, player_id in players:
        MatchParticipant.objects.create(match=match, player_id=player_id, position_num=position)
    return match


@transaction.atomic
def create_bracket(*, user, tournament_id):
    """対戦表を確定する（M-12）。組み合わせはランダム。"""
    t = Tournament.objects.select_for_update().get(pk=tournament_id)
    if t.organizer_id != user.pk:
        raise PermissionDenied
    _require(t.status == "scheduled" and timezone.now() >= t.entry_end_date,
             "受付終了後、開始前の大会だけ作成できます。")
    _require(not Bracket.objects.filter(tournament=t).exists(), "対戦表は作成済みです。")
    ids = list(t.entries.filter(status="confirmed").values_list("player_id", flat=True))
    _require(len(ids) >= 2, "参加者が2人以上必要です。")
    digest = hashlib.sha256(",".join(map(str, sorted(ids))).encode()).hexdigest()
    random.shuffle(ids)
    bracket = Bracket.objects.create(tournament=t, generation_hash=digest,
                                     created_at=timezone.now())
    if t.format_type == "round_robin":
        for number, pair in enumerate(combinations(ids, 2), 1):
            _new_match(bracket, 1, number, enumerate(pair, 1))
        return
    rounds = (len(ids) - 1).bit_length()
    upper = []
    for r in range(rounds, 1, -1):  # 決勝から順に作り、次試合を結ぶ
        upper = [_new_match(bracket, r, i + 1,
                            next_match=upper[i // 2] if upper else None,
                            next_position=i % 2 + 1 if upper else None)
                 for i in range(2 ** (rounds - r))]
    size = 2 ** (rounds - 1)
    byes = 2 ** rounds - len(ids)
    rest = iter(ids)
    for i in range(size):
        players = [(1, next(rest))] if i < byes else [(1, next(rest)), (2, next(rest))]
        match = _new_match(bracket, 1, i + 1, players,
                           status="bye" if i < byes else "pending",
                           next_match=upper[i // 2] if upper else None,
                           next_position=i % 2 + 1 if upper else None)
        if i < byes:
            _advance(match, players[0][1])


def _advance(match, winner_id):
    if match.next_match_id is None:
        return
    target = Match.objects.select_for_update().get(pk=match.next_match_id)
    current = target.participants.filter(position_num=match.next_position).first()
    if current and current.player_id == winner_id:
        return
    _require(target.status == "pending", "次の試合が開始済みのため変更できません。")
    if current:
        current.delete()
    MatchParticipant.objects.create(match=target, player_id=winner_id,
                                    position_num=match.next_position)


@transaction.atomic
def set_tournament_status(*, user, tournament_id, action):
    t = Tournament.objects.select_for_update().get(pk=tournament_id)
    if t.organizer_id != user.pk:
        raise PermissionDenied
    if action == "start":
        _require(t.status == "scheduled" and Bracket.objects.filter(tournament=t).exists(),
                 "対戦表を作成してから開始してください。")
        t.status = "running"
    else:
        open_matches = Match.objects.filter(bracket__tournament=t).exclude(
            status__in=["finished", "bye"] + (["canceled"] if t.format_type == "round_robin"
                                             else []))
        _require(t.status == "running" and not open_matches.exists(),
                 "すべての試合が終わるまで終了できません。")
        t.status = "finished"
    t.version += 1
    t.save()


def _snapshot(match, players):
    return {"status": match.status,
            "players": [{"id": p.player_id, "score": p.score, "result": p.result}
                        for p in players]}


@transaction.atomic
def operate_match(*, user, match_id, action, version, scores=None, reason="", confirm=False):
    """開始・結果報告・承認・修正依頼・訂正（M-13、M-14）。"""
    tid = Match.objects.values_list("bracket__tournament_id", flat=True).get(pk=match_id)
    t = Tournament.objects.select_for_update().get(pk=tid)
    match = Match.objects.select_for_update().get(pk=match_id)
    players = list(match.participants.select_related("player").order_by("position_num"))
    organizer = t.organizer_id == user.pk
    me = next((p.player for p in players if p.player.user_id == user.pk), None)
    if not (organizer or me):
        raise PermissionDenied
    _require(version == str(match.version), "他の操作で更新されています。再確認してください。")
    _require(t.status == "running" and len(players) == 2, "この試合は操作できません。")
    before, reason, old = _snapshot(match, players), reason.strip(), match.status

    if action == "start":
        _require(organizer and old == "pending", "開始できません。")
        match.status = "running"
    elif action in ("report", "correct"):
        if action == "report":
            _require(old == "running", "報告できる状態ではありません。")
            match.reported_by = None if organizer else me
        else:
            _require(organizer and reason and
                     old in ("approval_pending", "revision_requested", "finished"),
                     "主催者が理由を入力して訂正してください。")
            match.reported_by = None
        _require(scores and min(scores) >= 0, "得点は0以上の整数で入力してください。")
        a, b = scores
        _require(a != b or t.format_type == "round_robin", "引き分けは登録できません。")
        for p, score, other in zip(players, (a, b), (b, a)):
            p.score, p.is_approved, p.approved_at = score, False, None
            p.result = "win" if score > other else "loss" if score < other else "draw"
        finish = action == "correct" and (confirm or old == "finished")
        match.status = "finished" if finish else "approval_pending"
    elif action in ("approve", "reject"):
        _require(old == "approval_pending" or
                 (action == "approve" and organizer and old == "revision_requested"),
                 "承認待ちではありません。")
        opponent = me is not None and match.reported_by_id != me.pk
        if action == "reject":
            _require(opponent and reason, "相手選手が理由を入力してください。")
            match.status, match.revision_reason = "revision_requested", reason
        else:
            _require((opponent and old == "approval_pending") or (organizer and reason),
                     "相手選手の承認か、主催者の理由付き確定が必要です。")
            match.status = "finished"
    else:
        raise ValidationError("不明な操作です。")

    if match.status == "finished":
        match.completed_at = timezone.now()
        for p in players:
            p.is_approved, p.approved_at = True, match.completed_at
    match.version += 1
    for p in players:
        p.save()
    if match.status == "finished" and t.format_type == "single":
        winner = next(p for p in players if p.result == "win")
        _advance(match, winner.player_id)
        match.advanced_version = match.version
    match.save()
    if match.status == "finished":
        enqueue(user_ids=[p.player.user_id for p in players], notice_type="result",
                event=f"result:{match.pk}:{match.version}", text=f"{t.title} の試合結果が確定しました。")
    if action != "start":
        MatchResultLog.objects.create(match=match, operated_by=user, action=action,
                                      before_data=before, after_data=_snapshot(match, players),
                                      reason=reason or None, operated_at=timezone.now())
