from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Notification


@login_required
def notification_list_view(request):
    """自分に送られた通知の履歴。"""
    items = Notification.objects.filter(user=request.user).order_by("-id")[:50]
    return render(request, "notification_app/list.html", {"items": items})
