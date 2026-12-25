from typing import Any

from django.core.exceptions import ValidationError

from entry_app.models import Entry
from spectator_app.models import FavoritePlayer
from tournament_app.models import Tournament
from user_app.models import Player

from .dto import HomeContextDTO

MODE_ALL = "all"
MODE_SPECTATOR = "spectator"
MODE_PLAYER = "player"
MODE_ORGANIZER = "organizer"

ALLOWED_MODES: dict[str, str] = {
    MODE_ALL: "ホーム",
    MODE_SPECTATOR: "観戦者向け",
    MODE_PLAYER: "競技者向け",
    MODE_ORGANIZER: "主催者向け",
}

DEFAULT_MODE = MODE_ALL
HOME_LIST_LIMIT = 4


def _serialize_tournament(tournament: Tournament) -> dict[str, Any]:
    return {
        "id": tournament.id,
        "title": tournament.title,
        "game_title": tournament.game_title,
        "event_date": tournament.event_date,
        "status": tournament.status,
        "status_label": tournament.get_status_display(),
        "is_public": tournament.is_public,
    }


def get_home(user: Any, mode: str | None = None) -> HomeContextDTO:
    """利用モードに応じたホーム情報を取得する（M-03）。"""
    selected_mode = (mode or DEFAULT_MODE).strip()
    if selected_mode not in ALLOWED_MODES:
        raise ValidationError("利用モードの指定が正しくありません。")

    player = Player.objects.filter(user_id=user.id).first()
    player_id = player.id if player else None
    player_name = player.player_name if player else ""
    avatar_color = player.avatar_color if player else "blue"

    my_entries: list[dict[str, Any]] = []
    upcoming_matches: list[dict[str, Any]] = []
    running_tournaments: list[dict[str, Any]] = []
    organized_tournaments: list[dict[str, Any]] = []
    public_tournaments: list[dict[str, Any]] = []
    favorites: list[dict[str, Any]] = []
    # TODO: video_app/models.py のフィールド確定後に DB から取得する
    popular_clips: list[dict[str, Any]] = []

    if selected_mode == MODE_PLAYER:
        if player is not None:
            entries_qs = (
                Entry.objects.select_related("tournament")
                .filter(player_id=player.id, status="confirmed")
                .order_by("tournament__event_date", "tournament__id")[:HOME_LIST_LIMIT]
            )
            for entry in entries_qs:
                my_entries.append(
                    {
                        "entry_id": entry.id,
                        "tournament": _serialize_tournament(entry.tournament),
                        "is_checked_in": entry.is_checked_in,
                    }
                )
            # TODO: match_app/models.py のフィールド確定後に試合予定を DB から取得する
            # 各要素: {"scheduled_at": datetime, "opponent_name": str, "status": str, "status_label": str}

    elif selected_mode == MODE_ORGANIZER:
        running_qs = Tournament.objects.filter(
            organizer_id=user.id, status="running"
        ).order_by("event_date", "id")[:HOME_LIST_LIMIT]
        running_tournaments = [_serialize_tournament(t) for t in running_qs]

        all_org_qs = Tournament.objects.filter(organizer_id=user.id).order_by(
            "event_date", "id"
        )[:HOME_LIST_LIMIT]
        organized_tournaments = [_serialize_tournament(t) for t in all_org_qs]

    else:
        tournaments_qs = Tournament.objects.filter(is_public=True).order_by(
            "event_date", "id"
        )[:HOME_LIST_LIMIT]
        public_tournaments = [_serialize_tournament(t) for t in tournaments_qs]

        if selected_mode == MODE_SPECTATOR:
            fav_qs = (
                FavoritePlayer.objects.select_related("player")
                .filter(user_id=user.id)
                .order_by("-registered_at", "-id")[:HOME_LIST_LIMIT]
            )
            for fav in fav_qs:
                favorites.append(
                    {
                        "player_id": fav.player.id,
                        "player_name": fav.player.player_name,
                        "avatar_color": fav.player.avatar_color,
                    }
                )

    return HomeContextDTO(
        mode=selected_mode,
        mode_label=ALLOWED_MODES[selected_mode],
        player_id=player_id,
        player_name=player_name,
        avatar_color=avatar_color,
        my_entries=my_entries,
        upcoming_matches=upcoming_matches,
        running_tournaments=running_tournaments,
        organized_tournaments=organized_tournaments,
        public_tournaments=public_tournaments,
        favorites=favorites,
        popular_clips=popular_clips,
    )