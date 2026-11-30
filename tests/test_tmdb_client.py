from movies.tmdb_client import TMDBClient, poster_url


def test_poster_url():
    assert poster_url("/abc.jpg") == "https://image.tmdb.org/t/p/w300/abc.jpg"
    assert poster_url(None) is None and poster_url(float("nan")) is None


def test_no_key_means_no_requests():
    client = TMDBClient(None)
    assert not client.has_key
    assert client.find_by_imdb_id("tt0816692") is None
    assert client.trending() == []
