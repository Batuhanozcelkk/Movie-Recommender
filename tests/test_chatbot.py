from movies.chatbot import ChatSession, parse_message
from movies.recommender import Recommender


def test_series_and_year():
    query, f = parse_message("a funny series after 2015")
    assert f.kind == "series" and f.min_year == 2015 and f.genres == ["Comedy"]
    assert query == ""


def test_decade_and_movie():
    query, f = parse_message("sci-fi movie from the 90s about robots")
    assert f.kind == "movie" and (f.min_year, f.max_year) == (1990, 1999)
    assert f.genres == ["Sci-Fi"] and query == "about robots"


def test_rating_filter():
    _, f = parse_message("crime drama rated above 8")
    assert f.min_rating == 8.0 and set(f.genres) == {"Crime", "Drama"}


def test_turkish_words():
    _, f = parse_message("2018 sonrası korku dizi")
    assert f.kind == "series" and f.min_year == 2018 and f.genres == ["Horror"]


def test_plain_description_has_no_filters():
    query, f = parse_message("slow and sad story set in space")
    assert f.kind is None and f.genres == [] and "space" in query


def test_more_skips_shown_titles(titles):
    rec = Recommender(titles, method="tfidf")
    chat = ChatSession()
    first = chat.reply("space", rec, k=3)
    second = chat.reply("more", rec, k=3)
    assert not set(first["results"]["tconst"]) & set(second["results"]["tconst"])
