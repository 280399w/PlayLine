from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from tournament_app.models import Tournament
from .selectors import ALLOWED_MODES, get_home


@login_required
def home_view(request: HttpRequest) -> HttpResponse:
    """ログイン後のホーム画面（M-03）。"""
    mode = request.GET.get("mode")
    try:
        home_data = get_home(request.user, mode=mode)
    except ValidationError as exc:
        return render(
            request,
            "home_app/home.html",
            {
                "error_message": exc.messages[0],
                "allowed_modes": ALLOWED_MODES,
            },
            status=400,
        )

    return render(
        request,
        "home_app/home.html",
        {
            "home": home_data,
            "organized": Tournament.objects.filter(
                organizer=request.user, status__in=["scheduled", "running"]
            ).order_by("event_date")[:3],
            "allowed_modes": ALLOWED_MODES,
        },
        status=200,
    )