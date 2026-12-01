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
