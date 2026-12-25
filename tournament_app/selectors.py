from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError

from .dto import TournamentListItemDTO, TournamentSearchResultDTO
from .models import Tournament

TOURNAMENT_PAGE_SIZE = 20
ALLOWED_STATUSES = {"scheduled", "running", "finished", "canceled"}
JST = ZoneInfo("Asia/Tokyo")


def search_tournaments(
    *,
    title: str = "",
    game_title: str = "",
    event_date: date | None = None,
    status: str = "",
    page: int = 1,
    page_size: int = TOURNAMENT_PAGE_SIZE,
) -> TournamentSearchResultDTO:
    """公開大会を検索してページ単位で返す（M-07）。"""
    if page < 1:
        raise ValidationError("ページ番号は1以上の整数を指定してください。")

    normalized_status = status.strip()
    if normalized_status and normalized_status not in ALLOWED_STATUSES:
        raise ValidationError("指定された開催状況は存在しません。")

    qs = Tournament.objects.filter(is_public=True)

    normalized_title = title.strip()
    if normalized_title:
        qs = qs.filter(title__icontains=normalized_title)

    normalized_game = game_title.strip()
    if normalized_game:
        qs = qs.filter(game_title__icontains=normalized_game)

    if event_date is not None:
        start_jst = datetime.combine(event_date, time.min, tzinfo=JST)
        end_jst = start_jst + timedelta(days=1)
        qs = qs.filter(event_date__gte=start_jst, event_date__lt=end_jst)

    if normalized_status:
        qs = qs.filter(status=normalized_status)

    qs = qs.order_by("event_date", "id")

    total_count = qs.count()
    offset = (page - 1) * page_size
    rows = qs[offset : offset + page_size]

    items = [
        TournamentListItemDTO(
            id=row.id,
            title=row.title,
            game_title=row.game_title,
            event_date=row.event_date,
            status=row.status,
            status_label=row.get_status_display(),
        )
        for row in rows
    ]

    return TournamentSearchResultDTO(
        items=items,
        total_count=total_count,
        page=page,
        page_size=page_size,
        has_next=(offset + page_size) < total_count,
        has_prev=page > 1,
    )