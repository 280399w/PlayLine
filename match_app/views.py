from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from tournament_app.models import Tournament

from .models import Match
from .services import create_bracket, operate_match, set_tournament_status


@login_required
def bracket_view(request, tournament_id: int):
    """対戦表の表示と操作。主催者と参加者だけが開ける。"""
    t = get_object_or_404(Tournament, pk=tournament_id)
    organizer = t.organizer_id == request.user.pk
    if not organizer:
        get_object_or_404(t.entries, player__user=request.user, status="confirmed")
    if request.method == "POST":
        data = request.POST
        action = data.get("action", "")
        try:
            if action == "create":
                create_bracket(user=request.user, tournament_id=t.pk)
            elif action in ("open", "close"):
                set_tournament_status(user=request.user, tournament_id=t.pk,
                                      action="start" if action == "open" else "finish")
            else:
                match = get_object_or_404(Match, pk=data.get("match"), bracket__tournament=t)
                scores = None
                if action in ("report", "correct"):
                    try:
                        scores = (int(data["score1"]), int(data["score2"]))
                    except (KeyError, ValueError):
                        raise ValidationError("得点を入力してください。")
                operate_match(user=request.user, match_id=match.pk, action=action,
                              version=data.get("version", ""), scores=scores,
                              reason=data.get("reason", ""), confirm="confirm" in data)
            messages.success(request, "更新しました。")
        except ValidationError as exc:
            messages.error(request, exc.messages[0])
        response = redirect("match_app:bracket", t.pk)
        response.status_code = 303
        return response
    matches = (Match.objects.filter(bracket__tournament=t)
               .prefetch_related("participants__player")
               .order_by("round_number", "match_number"))
    return render(request, "match_app/bracket.html",
                  {"t": t, "matches": matches, "organizer": organizer})
