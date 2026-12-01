"""Small client for the TMDB API.

Owner: Member 2

Used to add plot summaries and posters to IMDb titles, and to get the
weekly trending list for the home page. Every public method works
without an API key (returns None / an empty list) so the app still runs.
"""

import requests

API_URL = "https://api.themoviedb.org/3"
POSTER_BASE_URL = "https://image.tmdb.org/t/p/"


def poster_url(poster_path, size: str = "w300"):
    """Turn a TMDB poster path like '/abc.jpg' into a full image URL."""
    if not isinstance(poster_path, str) or not poster_path:
        return None
    if poster_path.startswith("http"):
        return poster_path
    return f"{POSTER_BASE_URL}{size}{poster_path}"


class TMDBClient:
    def __init__(self, api_key: str | None = None, timeout: float = 10):
        self.api_key = api_key
        self.timeout = timeout
        self._cache: dict = {}

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)

    def _get(self, path: str, **params):
        """GET a TMDB endpoint. Returns parsed JSON, or None on any error."""
        if not self.has_key:
            return None
        key = (path, tuple(sorted(params.items())))
        if key in self._cache:
            return self._cache[key]
        try:
            response = requests.get(f"{API_URL}{path}", timeout=self.timeout,
                                    params={"api_key": self.api_key, **params})
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError):
            return None
        self._cache[key] = data
        return data

    def find_by_imdb_id(self, imdb_id: str) -> dict | None:
        """Return {'tmdb_id', 'media', 'overview', 'poster_path'} for an IMDb id, or None."""
        data = self._get(f"/find/{imdb_id}", external_source="imdb_id")
        if not data:
            return None
        for media, field in [("movie", "movie_results"), ("tv", "tv_results")]:
            results = data.get(field) or []
            if results:
                first = results[0]
                return {"tmdb_id": first.get("id"), "media": media,
                        "overview": first.get("overview") or None,
                        "poster_path": first.get("poster_path")}
        return None

    def search(self, title: str, year: int | None = None, kind: str = "movie") -> dict | None:
        """Find a title by name (and year). Used when we have no IMDb id.

        Returns the same fields as find_by_imdb_id, or None.
        """
        media = "movie" if kind == "movie" else "tv"
        params = {"query": title}
        if year:
            params["year" if media == "movie" else "first_air_date_year"] = int(year)
        data = self._get(f"/search/{media}", **params)
        results = (data or {}).get("results") or []
        if not results and year:              # years sometimes differ by one between sites
            return self.search(title, None, kind)
        if not results:
            return None
        first = results[0]
        return {"tmdb_id": first.get("id"), "media": media,
                "overview": first.get("overview") or None,
                "poster_path": first.get("poster_path")}

    def external_imdb_id(self, media: str, tmdb_id: int) -> str | None:
        data = self._get(f"/{media}/{tmdb_id}/external_ids")
        return data.get("imdb_id") if data else None

    def trending(self, media: str = "all", window: str = "week", limit: int = 20) -> list[dict]:
        """Return trending titles as [{'imdb_id', 'title', 'poster_path'}]."""
        data = self._get(f"/trending/{media}/{window}")
        if not data:
            return []
        items = []
        for result in data.get("results", []):
            kind = result.get("media_type")
            if kind not in ("movie", "tv"):
                continue
            imdb_id = self.external_imdb_id(kind, result["id"])
            if imdb_id:
                items.append({"imdb_id": imdb_id,
                              "title": result.get("title") or result.get("name"),
                              "poster_path": result.get("poster_path")})
            if len(items) >= limit:
                break
        return items
