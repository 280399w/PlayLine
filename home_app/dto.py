from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class HomeContextDTO:
    """ホーム画面へ渡すデータ。"""

    mode: str
    mode_label: str
    player_id: int | None
    player_name: str
    avatar_color: str
    my_entries: list[dict[str, Any]]
    upcoming_matches: list[dict[str, Any]]
    running_tournaments: list[dict[str, Any]]
    organized_tournaments: list[dict[str, Any]]
    public_tournaments: list[dict[str, Any]]
    favorites: list[dict[str, Any]]
    popular_clips: list[dict[str, Any]]