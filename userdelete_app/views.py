from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render

from entry_app.models import Entry
from tournament_app.models import Tournament
from user_app.models import User

OPEN = ["scheduled", "running"]


@login_required
def delete_view(request):
    """退会。履歴を残すため物理削除せず、アカウントを無効にする。"""
    error = ""
    if request.method == "POST":
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if not user.check_password(request.POST.get("password", "")):
                error = "パスワードが正しくありません。"
            elif Tournament.objects.filter(organizer=user, status__in=OPEN).exists():
                error = "終了していない主催大会があるため退会できません。"
            elif Entry.objects.filter(player__user=user, status="confirmed",
                                      tournament__status__in=OPEN).exists():
                error = "参加中の大会があるため退会できません。"
            else:
                user.is_active = False
                user.save(update_fields=["is_active"])
        if not error:
            logout(request)
            return redirect("login_app:login")
    return render(request, "userdelete_app/delete.html", {"error": error})
