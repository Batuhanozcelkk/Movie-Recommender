from movies.home_sections import hidden_gems, home_rows, top_rated


def test_top_rated_last_10_years(titles):
    rows = top_rated(titles, "movie")
    assert (rows["startYear"] > 2016).all() and (rows["numVotes"] >= 25000).all()
    assert list(rows["averageRating"]) == sorted(rows["averageRating"], reverse=True)


def test_hidden_gems_do_not_overlap_top_rated(titles):
    gems = set(hidden_gems(titles, seed=1)["tconst"])
    top = set(top_rated(titles, "movie")["tconst"]) | set(top_rated(titles, "series")["tconst"])
    assert gems and not gems & top


def test_home_rows_without_tmdb_key(titles):
    headings = [h for h, _ in home_rows(titles, client=None, seed=1)]
    assert headings[0] == "Trending Now" and "Hidden Gems" in headings
