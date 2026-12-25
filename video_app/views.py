from pathlib import Path

from django.conf import settings
from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Video


def _published():
    return Video.objects.filter(is_published=True, published_at__lte=timezone.now())


def video_list_view(request):
    videos = _published().order_by("-published_at", "-id")
    genre = request.GET.get("genre", "")
    if genre:
        videos = videos.filter(genre=genre)
    page = Paginator(videos, 6).get_page(request.GET.get("page"))
    return render(request, "video_app/list.html", {"page": page, "genre": genre})


def video_detail_view(request, pk: int):
    return render(request, "video_app/detail.html",
                  {"video": get_object_or_404(_published(), pk=pk)})


def video_content_view(request, pk: int):
    """保存キーを公開せずに配信する（M-21）。"""
    video = get_object_or_404(_published(), pk=pk)
    root = Path(getattr(settings, "VIDEO_ROOT", settings.BASE_DIR / "private_videos")).resolve()
    path = (root / video.video_url).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise Http404
    return FileResponse(path.open("rb"))
