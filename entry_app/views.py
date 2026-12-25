from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from tournament_app.models import Tournament

from .models import Entry
from .services import check_in, correct_check_in, register_entry


@require_POST
@login_required
def entry_view(request, tournament_id: int):
    try:
        register_entry(user=request.user, tournament_id=tournament_id)
        messages.success(request, "参加登録しました。")
    except Tournament.DoesNotExist:
        raise Http404
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    response = redirect("tournament_app:detail", tournament_id)
    response.status_code = 303
    return response


def _update_checkin(request, entry_id: int, service, **kwargs):
    entry = get_object_or_404(
        Entry.objects.filter(Q(player__user=request.user)
                             | Q(tournament__organizer=request.user)), pk=entry_id)
    try:
        service(user=request.user, entry_id=entry_id,
                version=request.POST.get("version", ""), **kwargs)
        messages.success(request, "受付状態を更新しました。")
    except Entry.DoesNotExist:
        raise PermissionDenied
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    response = redirect("tournament_app:detail", entry.tournament_id)
    response.status_code = 303
    return response


@require_POST
@login_required
def check_in_view(request, entry_id: int):
    return _update_checkin(request, entry_id, check_in)


@require_POST
@login_required
def correct_check_in_view(request, entry_id: int):
    return _update_checkin(request, entry_id, correct_check_in,
                           value=request.POST.get("value") == "1",
                           reason=request.POST.get("reason", ""))


@login_required
def my_tournaments_view(request):
    """参加大会と主催大会の一覧（M-11）。試合情報は対戦表の実装時に追加する。"""
    entries = (Entry.objects.filter(player__user=request.user)
               .select_related("tournament").order_by("tournament__event_date"))
    organized = Tournament.objects.filter(organizer=request.user).order_by("event_date")
    return render(request, "entry_app/mine.html",
                  {"entries": entries, "organized": organized})
