"""Chat logic: reading filters from the user's message.

Owner: Member 4

Rule-based, no external AI service. Examples it should understand:
"a funny series after 2015", "sci-fi movie from the 90s", "rated above 8".
The words used as filters are removed and the rest is sent to the
recommender as the search text.
"""

from dataclasses import dataclass, field


@dataclass
class Filters:
    title_type: str | None = None        # "movie" or "series"
    min_year: int | None = None
    max_year: int | None = None
    genres: list[str] = field(default_factory=list)
    min_rating: float | None = None


def parse_message(text: str) -> tuple[str, Filters]:
    """Split a message into (search text, filters)."""
    raise NotImplementedError


class ChatSession:
    """Keeps the messages of one conversation (in memory only)."""

    def __init__(self):
        self.history: list[dict] = []

    def reply(self, text: str, recommender) -> dict:
        """Return {'text': ..., 'results': [...]} for a user message."""
        raise NotImplementedError
