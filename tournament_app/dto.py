from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TournamentListItemDTO:
    """大会一覧の1行分の表示情報。"""

    id: int
    title: str
    game_title: str
    event_date: datetime
    status: str
    status_label: str


@dataclass(frozen=True)
class TournamentSearchResultDTO:
    """大会検索結果（ページ情報付き）。"""

    items: list[TournamentListItemDTO]
    total_count: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool