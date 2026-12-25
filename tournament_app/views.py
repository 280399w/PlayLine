from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from .forms import TournamentForm, TournamentSearchForm
from .models import Tournament
from .selectors import search_tournaments


def tournament_list_view(request: HttpRequest) -> HttpResponse:
    """公開大会の一覧・検索画面（M-07 / S-02）。"""
    form = TournamentSearchForm(request.GET)
    if not form.is_valid():
        return render(
            request,
            "tournament_app/tournament_list.html",
            {
                "form": form,
                "result": None,
            },
            status=400,
        )

    cleaned = form.cleaned_data
    try:
        result = search_tournaments(
            title=cleaned.get("title", ""),
            game_title=cleaned.get("game_title", ""),
            event_date=cleaned.get("event_date"),
            status=cleaned.get("status", ""),
            page=cleaned.get("page", 1),
        )
    except ValidationError as exc:
        form.add_error(None, exc.messages[0])
        return render(
            request,
            "tournament_app/tournament_list.html",
            {
                "form": form,
                "result": None,
            },
            status=400,
        )

    # ページ遷移リンク用に page を除いたクエリ文字列を保持
    query_params = request.GET.copy()
    query_params.pop("page", None)

    return render(
        request,
        "tournament_app/tournament_list.html",
        {
            "form": form,
            "result": result,
            "query_string": query_params.urlencode(),
        },
        status=200,
    )

@login_required
def tournament_create_view(request: HttpRequest) -> HttpResponse:
    form = TournamentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.instance.organizer = request.user
        tournament = form.save()
        return redirect("tournament_app:detail", tournament.pk)
    return render(request, "tournament_app/form.html", {"form": form})


def tournament_detail_view(request: HttpRequest, pk: int) -> HttpResponse:
    visible = Q(is_public=True)
    if request.user.is_authenticated:
        visible |= Q(organizer=request.user)
    t = get_object_or_404(Tournament.objects.filter(visible), pk=pk)
    entries = t.entries.filter(status="confirmed").select_related("player")
    mine = (entries.filter(player__user=request.user).first()
            if request.user.is_authenticated else None)
    return render(request, "tournament_app/detail.html",
                  {"t": t, "entries": entries, "mine": mine})


@login_required
@transaction.atomic
def tournament_edit_view(request: HttpRequest, pk: int) -> HttpResponse:
    """大会編集（M-06）。主催者のみ、version で競合を検出する。"""
    t = get_object_or_404(Tournament.objects.select_for_update(), pk=pk, organizer=request.user)
    if t.status in ("finished", "canceled"):
        return HttpResponse("終了・中止した大会は編集できません。", status=409)
    version = t.version
    form = TournamentForm(request.POST or None, instance=t)
    status = 200
    if request.method == "POST":
        if request.POST.get("version") != str(version):
            form.add_error(None, "他の操作で更新されています。画面を開き直してください。")
            status = 409
        elif form.is_valid():
            count = t.entries.filter(status="confirmed").count()
            if form.cleaned_data["max_participants"] < count:
                form.add_error("max_participants", f"参加者数（{count}人）以上にしてください。")
            else:
                form.instance.version = version + 1
                form.save()
                return redirect("tournament_app:detail", pk)
    return render(request, "tournament_app/form.html",
                  {"form": form, "version": version}, status=status)
