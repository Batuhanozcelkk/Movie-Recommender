"""Small client for the TMDB API.

Owner: Member 2

Used to add plot summaries and posters to IMDb titles, and to get the
weekly trending list for the home page. Every public method must work
without an API key (return None / an empty list) so the app still runs.
"""

POSTER_BASE_URL = "https://image.tmdb.org/t/p/"


def poster_url(poster_path: str | None, size: str = "w300") -> str | None:
    """Turn a TMDB poster path into a full image URL."""
    raise NotImplementedError


class TMDBClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)

    def find_by_imdb_id(self, imdb_id: str) -> dict | None:
        """Return {'tmdb_id', 'overview', 'poster_path'} for an IMDb id, or None."""
        raise NotImplementedError

    def trending(self, media: str = "all", window: str = "week") -> list[dict]:
        """Return the trending titles, each with at least 'imdb_id' when available."""
        raise NotImplementedError
