from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone

from billing_app.models import UserSubscription

from user_app.models import Player, User

from .forms import ProfileForm

COLORS = ["blue", "green", "orange", "purple"]


@login_required
def profile_view(request):
    """公開プロフィールの登録と更新（M-03）。初回保存で選手情報を作る。"""
    player = Player.objects.filter(user=request.user).first()
    initial = {"player_name": player.player_name, "profile": player.profile,
               "avatar_color": player.avatar_color} if player else None
    form = ProfileForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            User.objects.select_for_update().get(pk=request.user.pk)
            player, created = Player.objects.update_or_create(
                user=request.user,
                defaults={"player_name": form.cleaned_data["player_name"],
                          "profile": form.cleaned_data["profile"] or None})
            color = form.cleaned_data["avatar_color"]
            if color or created:
                player.avatar_color = color or COLORS[player.pk % len(COLORS)]
                player.save(update_fields=["avatar_color"])
        messages.success(request, "プロフィールを保存しました。")
        response = redirect("edit_user_information_app:profile")
        response.status_code = 303
        return response
    return render(request, "edit_user_information_app/profile.html",
                  {"form": form, "player": player,
                   "sub": UserSubscription.objects.filter(
                       user=request.user, status="active",
                       expires_at__gt=timezone.now()).first()})
