"""Small client for the TMDB API.

Owner: Member 2

Used to add plot summaries and posters to IMDb titles, and to get the
weekly trending list for the home page. Every public method works
without an API key (returns None / an empty list) so the app still runs.
"""

import threading
import time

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
    def __init__(self, api_key: str | None = None, timeout: float = 10, cache: bool = True):
        # strip spaces and quotes that often come along when the key is pasted
        self.api_key = (api_key or "").strip().strip('"').strip("'") or None
        self.timeout = timeout
        self.use_cache = cache
        self.last_error: str | None = None
        self._cache: dict = {}
        self._local = threading.local()   # one connection per thread, reused between requests

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)

    @property
    def uses_token(self) -> bool:
        """TMDB gives two kinds of key: a short 32-character "API Key" and a long
        "Read Access Token" (starts with eyJ). Both work, but are sent differently."""
        return bool(self.api_key) and len(self.api_key) > 40

    def _session(self) -> requests.Session:
        if not hasattr(self._local, "session"):
            self._local.session = requests.Session()
        return self._local.session

    def _request(self, path: str, params: dict, retries: int = 3):
        """Send one GET. Waits and tries again when TMDB says "too many requests" (429)."""
        if self.uses_token:
            kwargs = {"params": params, "headers": {"Authorization": f"Bearer {self.api_key}"}}
        else:
            kwargs = {"params": {"api_key": self.api_key, **params}}
        for attempt in range(retries + 1):
            response = self._session().get(f"{API_URL}{path}", timeout=self.timeout, **kwargs)
            if response.status_code != 429 or attempt == retries:
                return response
            time.sleep(float(response.headers.get("Retry-After", 2)) + attempt)
        return response

    def _get(self, path: str, **params):
        """GET a TMDB endpoint. Returns parsed JSON, or None on any error.

        The reason for the last failure is kept in self.last_error.
        """
        if not self.has_key:
            self.last_error = "no API key"
            return None
        key = (path, tuple(sorted(params.items())))
        if key in self._cache:
            return self._cache[key]
        try:
            response = self._request(path, params)
        except requests.RequestException as error:
            detail = str(error).split("(Caused by")[-1].strip(" )")[:160]
            self.last_error = f"could not reach TMDB ({type(error).__name__}: {detail})"
            return None
        if response.status_code != 200:
            try:
                message = response.json().get("status_message", "")
            except ValueError:
                message = response.text[:120]
            self.last_error = f"HTTP {response.status_code}: {message}"
            return None
        self.last_error = None
        data = response.json()
        if self.use_cache:
            self._cache[key] = data
        return data

    def check(self) -> str | None:
        """Make one small test request. Returns None if the key works, else the reason."""
        if self._get("/configuration") is None:
            return self.last_error
        return None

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

    def tv_details(self, tmdb_id: int) -> dict | None:
        """Series facts: status ("Returning Series", "Ended", "Canceled"...), season and
        episode counts, first/last air date and the next episode if one is announced."""
        return self._get(f"/tv/{tmdb_id}")

    def tv_season(self, tmdb_id: int, season: int) -> list[dict]:
        """Episodes of one season: episode_number, name, overview, air_date, still_path."""
        data = self._get(f"/tv/{tmdb_id}/season/{season}")
        return (data or {}).get("episodes") or []

    def trailer_for(self, tconst: str, kind: str) -> str | None:
        """YouTube id of the best trailer of a title, or None if TMDB has none.

        Movies can be asked for by IMDb id directly (one request); series need
        their TMDB id first. Raises ConnectionError when TMDB could not be
        reached, so a caller can tell "no trailer" from "try again later".
        """
        params = {"include_video_language": "en,null"}
        data = None
        if kind == "movie":
            data = self._get(f"/movie/{tconst}/videos", **params)
        if data is None:
            self._raise_if_unreachable()
            found = self.find_by_imdb_id(tconst)
            if found is None:
                self._raise_if_unreachable()
                return None
            data = self._get(f"/{found['media']}/{found['tmdb_id']}/videos", **params)
            if data is None:
                self._raise_if_unreachable()
                return None
        return best_trailer(data.get("results") or [])

    def _raise_if_unreachable(self):
        """A 404 means "not on TMDB"; any other failure means we should try again later."""
        if self.last_error and not self.last_error.startswith("HTTP 404"):
            raise ConnectionError(self.last_error)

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


VIDEO_TYPE_ORDER = {"Trailer": 0, "Teaser": 1, "Clip": 2}


def best_trailer(videos: list[dict]) -> str | None:
    """Pick one YouTube video: an official English trailer if there is one,
    then any trailer, then a teaser, then a clip. Among equals, the first
    published (the original trailer rather than a re-release)."""
    usable = [v for v in videos
              if v.get("site") == "YouTube" and v.get("key") and v.get("type") in VIDEO_TYPE_ORDER]
    if not usable:
        return None
    usable.sort(key=lambda v: (VIDEO_TYPE_ORDER[v["type"]],
                               not v.get("official", False),
                               v.get("iso_639_1") != "en",
                               v.get("published_at") or "9999"))
    return usable[0]["key"]
