from movies.chatbot import Filters
from movies.recommender import Recommender


def make(titles):
    rec = Recommender(titles, method="tfidf")
    rec.build()
    return rec


def test_space_query_finds_space_films(titles):
    top = make(titles).recommend("astronaut alone in space", k=3)
    assert {"The Martian", "Interstellar", "Moon"} & set(top["primaryTitle"])


def test_filters_are_applied(titles):
    top = make(titles).recommend("family", Filters(kind="series", min_year=2020), k=10)
    assert (top["kind"] == "series").all() and (top["startYear"] >= 2020).all()


def test_empty_query_returns_best_rated(titles):
    top = make(titles).recommend("", Filters(kind="series"), k=1)
    assert top.iloc[0]["primaryTitle"] == "Breaking Bad"


def test_similar_excludes_itself(titles):
    rec = make(titles)
    tconst = titles[titles["primaryTitle"] == "Arrival"].iloc[0]["tconst"]
    similar = rec.similar_to(tconst, k=5)
    assert tconst not in set(similar["tconst"]) and len(similar) == 5


def test_no_word_match_falls_back_to_best_rated(titles):
    top = make(titles).recommend("zzzz qqqq", Filters(kind="movie"), k=3)
    assert len(top) == 3 and (top["similarity"] == 0).all()
