import uuid
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from tournament_app.models import Tournament
from user_app.models import User

from .models import ContractQuote, PaymentEvent, Plan, TournamentContract, UserSubscription


def _require(ok, message):
    if not ok:
        raise ValidationError(message)


def create_quote(*, user, plan_ids, tournament_id=None):
    """金額はサーバ側で確定する。有効期限は15分（M-25）。"""
    plans = list(Plan.objects.filter(pk__in=plan_ids, is_active=True))
    types = sorted(p.plan_type for p in plans)
    tournament = None
    if tournament_id:
        tournament = Tournament.objects.get(pk=tournament_id, organizer=user)
        _require(types in (["tournament"], ["featured", "tournament"]),
                 "人数別プランを1つ選んでください。")
        _require(all(p.max_players is None or p.max_players >= tournament.max_participants
                     for p in plans if p.plan_type == "tournament"), "定員に合わないプランです。")
        _require(tournament.status == "scheduled" and tournament.event_date > timezone.now(),
                 "未開催の大会だけ契約できます。")
    else:
        _require(types == ["monthly"], "月額プランを選んでください。")
    return ContractQuote.objects.create(
        id=uuid.uuid4(), user=user, tournament=tournament,
        contract_type="tournament" if tournament else "monthly",
        snapshot={"plans": [{"id": p.pk, "name": p.name, "price": p.price} for p in plans]},
        total_yen=sum(p.price for p in plans), expires_at=timezone.now() + timedelta(minutes=15))


@transaction.atomic
def apply_quote(*, user, quote_id):
    User.objects.select_for_update().get(pk=user.pk)
    quote = ContractQuote.objects.select_for_update().get(pk=quote_id, user=user)
    now = timezone.now()
    _require(quote.consumed_at is None and quote.expires_at > now,
             "見積の期限が切れたか、申込済みです。")
    key, due = uuid.uuid4(), now + timedelta(days=1)
    alive = Q(payment_status="paid", expires_at__gt=now) | Q(payment_status="unpaid",
                                                              payment_due_at__gt=now)
    if quote.tournament_id:
        t = Tournament.objects.select_for_update().get(pk=quote.tournament_id)
        _require(not TournamentContract.objects.filter(alive, tournament=t).exists(),
                 "この大会は申込済みです。")
        for plan in quote.snapshot["plans"]:
            TournamentContract.objects.create(
                tournament=t, plan_id=plan["id"], price=plan["price"], application_key=key,
                contracted_at=now, payment_due_at=due, starts_at=now,
                expires_at=t.event_end_date, applied_by=user)
    else:
        _require(not UserSubscription.objects.filter(alive, user=user).exists(),
                 "月額プランは申込済みです。")
        plan = quote.snapshot["plans"][0]
        UserSubscription.objects.create(
            user=user, plan_id=plan["id"], price=plan["price"], application_key=key,
            payment_due_at=due, started_at=now, expires_at=now + timedelta(days=30))
    quote.consumed_at, quote.application_key = now, key
    quote.save()


@transaction.atomic
def mock_pay(*, user, key):
    """決済事業者が決まるまでの模擬決済。実際の請求は行わない。"""
    quote = ContractQuote.objects.select_for_update().get(application_key=key, user=user)
    model = TournamentContract if quote.tournament_id else UserSubscription
    rows = model.objects.select_for_update().filter(
        application_key=key, payment_status="unpaid", payment_due_at__gt=timezone.now())
    _require(rows.exists(), "支払える申込がありません。")
    now = timezone.now()
    rows.update(payment_status="paid", status="active", payment_method="mock",
                transaction_id=f"mock-{key}")
    PaymentEvent.objects.create(provider="mock", event_id=str(key), application_key=key,
                                transaction_id=f"mock-{key}", amount_yen=quote.total_yen,
                                currency="JPY", event_type="paid", processed_at=now,
                                received_at=now)
