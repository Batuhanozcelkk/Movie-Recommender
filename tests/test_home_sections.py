import pandas as pd

from movies.home_sections import (browse_rows, genre_counts, genre_page, hidden_gems,
                                  home_rows, top_rated, weighted_rating)


def test_weighted_rating_prefers_many_votes():
    # plus a few ordinary titles so the average (C) is realistic, about 6.5
    df = pd.DataFrame({"averageRating": [9.4, 8.6, 6.0, 6.2, 6.0, 5.8, 6.1],
                       "numVotes": [30000, 2000000, 50000, 40000, 20000, 60000, 30000]})
    w = weighted_rating(df)
    assert w[1] > w[0]                       # 8.6 with 2M votes beats 9.4 with 30k
    assert w[0] < 9.4 and w[2] > 6.0         # both pulled toward the average


def test_top_rated_last_10_years(titles):
    rows = top_rated(titles, "movie")
    assert (rows["startYear"] > 2016).all() and (rows["numVotes"] >= 25000).all()
    assert list(rows["weighted"]) == sorted(rows["weighted"], reverse=True)


def test_hidden_gems_do_not_overlap_top_rated(titles):
    gems = set(hidden_gems(titles, seed=1)["tconst"])
    top = set(top_rated(titles, "movie")["tconst"]) | set(top_rated(titles, "series")["tconst"])
    assert gems and not gems & top


def test_home_rows_without_tmdb_key(titles):
    headings = [h for h, _ in home_rows(titles, client=None, seed=1)]
    assert headings[0] == "Trending Now" and "Hidden Gems" in headings


def test_browse_rows_only_one_kind(titles):
    for kind in ["movie", "series"]:
        rows = browse_rows(titles, kind, seed=1)
        assert rows
        for _, df in rows:
            assert (df["kind"] == kind).all()


def test_genre_counts_and_page(titles):
    counts = dict(genre_counts(titles, min_titles=1))
    assert counts["Drama"] >= counts["Horror"] > 0

    found, total = genre_page(titles, "Horror", kind="movie", sort="popular", per_page=3)
    assert len(found) <= 3 and total >= len(found)
    assert found["genres"].str.contains("Horror").all() and (found["kind"] == "movie").all()
    assert list(found["numVotes"]) == sorted(found["numVotes"], reverse=True)

    newest, _ = genre_page(titles, "Drama", sort="newest")
    assert list(newest["startYear"]) == sorted(newest["startYear"], reverse=True)


def test_genre_match_is_exact(titles):
    # "Music" must not match "Musical"
    found, _ = genre_page(titles, "Music", sort="popular", per_page=100)
    for genres in found["genres"]:
        assert "Music" in genres.split(",")
