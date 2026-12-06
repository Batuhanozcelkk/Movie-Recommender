from movies.tmdb_client import TMDBClient, poster_url


def test_poster_url():
    assert poster_url("/abc.jpg") == "https://image.tmdb.org/t/p/w300/abc.jpg"
    assert poster_url(None) is None and poster_url(float("nan")) is None


def test_no_key_means_no_requests():
    client = TMDBClient(None)
    assert not client.has_key
    assert client.find_by_imdb_id("tt0816692") is None
    assert client.trending() == []


def test_key_cleanup_and_type():
    assert TMDBClient(' "abc123" ').api_key == "abc123"
    assert not TMDBClient("a" * 32).uses_token
    assert TMDBClient("eyJ" + "a" * 200).uses_token


def test_error_is_reported(monkeypatch):
    class Response:
        status_code = 401
        def json(self):
            return {"status_message": "Invalid API key"}

    client = TMDBClient("x" * 32)
    monkeypatch.setattr(client, "_request", lambda path, params: Response())
    assert client.check() == "HTTP 401: Invalid API key"


from movies.tmdb_client import best_trailer


def test_best_trailer_prefers_official_english_trailer():
    videos = [
        {"site": "YouTube", "key": "clip1", "type": "Clip", "official": True, "iso_639_1": "en"},
        {"site": "YouTube", "key": "fan", "type": "Trailer", "official": False, "iso_639_1": "en"},
        {"site": "Vimeo", "key": "vimeo", "type": "Trailer", "official": True, "iso_639_1": "en"},
        {"site": "YouTube", "key": "rerelease", "type": "Trailer", "official": True, "iso_639_1": "en",
         "published_at": "2020-01-01"},
        {"site": "YouTube", "key": "original", "type": "Trailer", "official": True, "iso_639_1": "en",
         "published_at": "2014-05-01"},
    ]
    assert best_trailer(videos) == "original"
    assert best_trailer([{"site": "YouTube", "key": "t", "type": "Teaser"}]) == "t"
    assert best_trailer([{"site": "YouTube", "key": "b", "type": "Behind the Scenes"}]) is None


class FakeVideoClient(TMDBClient):
    """Answers like TMDB: movie tt1 has a trailer by IMDb id, series tt2 needs /find first."""

    def __init__(self, unreachable=False):
        super().__init__("x" * 32)
        self.unreachable = unreachable
        self.paths = []

    def _get(self, path, **params):
        self.paths.append(path)
        if self.unreachable:
            self.last_error = "could not reach TMDB (ConnectionError)"
            return None
        answers = {
            "/movie/tt1/videos": {"results": [{"site": "YouTube", "key": "movieKey", "type": "Trailer"}]},
            "/find/tt2": {"tv_results": [{"id": 77}]},
            "/tv/77/videos": {"results": [{"site": "YouTube", "key": "tvKey", "type": "Trailer"}]},
            "/find/tt3": {"movie_results": [], "tv_results": []},
        }
        if path in answers:
            self.last_error = None
            return answers[path]
        self.last_error = "HTTP 404: not found"
        return None


def test_trailer_for_movie_and_series():
    client = FakeVideoClient()
    assert client.trailer_for("tt1", "movie") == "movieKey"
    assert client.paths == ["/movie/tt1/videos"]                  # one request for a movie
    assert client.trailer_for("tt2", "series") == "tvKey"
    assert client.trailer_for("tt3", "movie") is None             # not on TMDB at all


def test_trailer_for_raises_when_offline():
    import pytest
    with pytest.raises(ConnectionError):
        FakeVideoClient(unreachable=True).trailer_for("tt1", "movie")
