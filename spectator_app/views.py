from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from match_app.models import Match
from notification_app.services import enqueue
from tournament_app.models import Tournament
from user_app.models import Player

from .models import FavoritePlayer


def _history(player):
    return (Match.objects.filter(status="finished", bracket__tournament__is_public=True,
                                 participants__player=player)
            .select_related("bracket__tournament").prefetch_related("participants__player")
            .order_by("-completed_at"))


def player_list_view(request):
    """選手の検索と一覧（M-17）。"""
    query = request.GET.get("q", "").strip()[:50]
    players = Player.objects.filter(user__is_active=True).order_by("id")
    if query:
        players = players.filter(player_name__icontains=query)
    return render(request, "spectator_app/players.html",
                  {"players": players[:50], "q": query})


def player_detail_view(request, pk: int):
    """選手詳細と対戦履歴。rival を指定すると2人の対戦だけを表示する。"""
    player = get_object_or_404(Player, pk=pk, user__is_active=True)
    matches = _history(player)
    rival = request.GET.get("rival", "")
    if rival.isdecimal() and int(rival) != player.pk:
        matches = matches.filter(pk__in=Match.objects.filter(participants__player_id=rival))
    favorite = (request.user.is_authenticated and
                FavoritePlayer.objects.filter(user=request.user, player=player).exists())
    rivals = Player.objects.exclude(pk=pk).filter(user__is_active=True).order_by("id")
    return render(request, "spectator_app/player.html",
                  {"player": player, "matches": matches[:50], "favorite": favorite,
                   "rivals": rivals, "rival": rival})


@require_POST
@login_required
def favorite_view(request, pk: int):
    """お気に入りの登録と解除（M-18）。二重送信でも結果は変わらない。"""
    player = get_object_or_404(Player, pk=pk, user__is_active=True)
    if request.POST.get("action") == "remove":
        FavoritePlayer.objects.filter(user=request.user, player=player).delete()
    else:
        FavoritePlayer.objects.get_or_create(user=request.user, player=player,
                                             defaults={"registered_at": timezone.now()})
    response = redirect("spectator_app:player", pk)
    response.status_code = 303
    return response


@login_required
def favorites_view(request):
    favorites = FavoritePlayer.objects.filter(user=request.user).select_related("player")
    return render(request, "spectator_app/favorites.html", {"favorites": favorites})


def watch_view(request, tournament_id: int):
    """観戦画面（M-20）。主催者は配信情報を更新できる（M-16）。"""
    visible = Q(is_public=True)
    if request.user.is_authenticated:
        visible |= Q(organizer=request.user)
    t = get_object_or_404(Tournament.objects.filter(visible), pk=tournament_id)
    organizer = request.user.pk == t.organizer_id
    if request.method == "POST":
        if not organizer:
            raise PermissionDenied
        try:
            _update_stream(t, request.POST)
            messages.success(request, "配信情報を更新しました。")
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
        response = redirect("spectator_app:watch", t.pk)
        response.status_code = 303
        return response
    matches = (Match.objects.filter(bracket__tournament=t).exclude(status="bye")
               .prefetch_related("participants__player")
               .order_by("round_number", "match_number"))
    return render(request, "spectator_app/watch.html",
                  {"t": t, "matches": matches, "organizer": organizer})


@transaction.atomic
def _update_stream(tournament, data):
    match = get_object_or_404(Match.objects.select_for_update(), pk=data.get("match"),
                              bracket__tournament=tournament)
    if data.get("version") != str(match.version):
        raise ValidationError("他の操作で更新されています。再確認してください。")
    url, status = data.get("stream_url", "").strip(), data.get("stream_status")
    if url:
        if len(url) > 500:
            raise ValidationError("URLは500文字以内にしてください。")
        URLValidator(schemes=["https"], message="https のURLを入力してください。")(url)
    current = match.stream_status
    if status != current and (current, status) not in [("offline", "live"), ("live", "ended")]:
        raise ValidationError("配信状態は「配信前→配信中→終了」の順に変更してください。")
    if status == "live" and not url:
        raise ValidationError("配信中にするにはURLが必要です。")
    match.stream_url, match.stream_status = url or None, status
    match.version += 1
    match.save()
    if current != "live" and status == "live":
        ids = FavoritePlayer.objects.filter(
            player__match_participations__match=match).values_list("user_id", flat=True)
        enqueue(user_ids=ids, notice_type="stream", event=f"stream:{match.pk}",
                text=f"{tournament.title} でお気に入り選手の配信が始まりました。")
