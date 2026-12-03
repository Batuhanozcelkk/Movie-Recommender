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


def _similar_titles(titles, name, k=6):
    rec = make(titles)
    tconst = titles[titles["primaryTitle"] == name].iloc[0]["tconst"]
    return rec.similar_to(tconst, k=k)


def test_similar_titles_share_a_genre(titles):
    similar = _similar_titles(titles, "Dune: Part Two")
    for genres in similar["genres"]:
        assert set(genres.split(",")) & {"Action", "Adventure", "Sci-Fi"}
    assert "Succession" not in set(similar["primaryTitle"])


def test_similar_to_space_film_finds_space_films(titles):
    similar = set(_similar_titles(titles, "The Martian", k=5)["primaryTitle"])
    assert similar & {"Interstellar", "Moon", "Arrival", "Dune: Part Two"}


def test_jaccard():
    from movies.recommender import jaccard
    assert jaccard({"A", "B"}, {"B", "C"}) == 1 / 3
    assert jaccard(set(), {"A"}) == 0.0


def test_load_or_build_tfidf_does_not_cache(titles, tmp_path):
    rec = Recommender(titles, method="tfidf")
    assert rec.load_or_build(tmp_path / "emb.npz") == "built"
    assert not (tmp_path / "emb.npz").exists()


def test_saved_embeddings_must_match_titles(titles, tmp_path):
    import numpy as np
    rec = Recommender(titles, method="embedding")
    rec.vectors = np.random.rand(len(titles), 8)
    path = tmp_path / "emb.npz"
    rec.save_embeddings(path)
    other = Recommender(titles.iloc[:10], method="embedding")
    assert other.load_embeddings(path) is False       # different titles: rebuild instead
