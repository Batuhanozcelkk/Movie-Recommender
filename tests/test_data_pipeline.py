"""Tests for movies/data_pipeline.py using small made-up IMDb files."""

import pandas as pd
import pytest

from movies.data_pipeline import build_imdb_list, filter_titles, load_basics, load_ratings

BASICS = """tconst\ttitleType\tprimaryTitle\toriginalTitle\tisAdult\tstartYear\tendYear\truntimeMinutes\tgenres
tt01\tmovie\tGood Movie\tGood Movie\t0\t2010\t\\N\t120\tDrama,Sci-Fi
tt02\tshort\tA Short\tA Short\t0\t2015\t\\N\t10\tShort
tt03\tmovie\tToo Short Movie\tToo Short Movie\t0\t2012\t\\N\t45\tComedy
tt04\ttvSeries\tGood Series\tGood Series\t0\t2018\t2022\t50\tCrime,Drama
tt05\ttvSeries\tReality Show\tReality Show\t0\t2019\t\\N\t40\tReality-TV
tt06\tmovie\tAdult Movie\tAdult Movie\t1\t2011\t\\N\t90\tDrama
tt07\tmovie\tFew Votes Old\tFew Votes Old\t0\t2005\t\\N\t100\tHorror
tt08\tmovie\tNew Movie\tNew Movie\t0\t2026\t\\N\t110\tThriller
tt09\ttvEpisode\tAn Episode\tAn Episode\t0\t2020\t\\N\t45\tDrama
tt10\tmovie\t"Quoted" Title\t"Quoted" Title\t0\t2016\t\\N\t95\tAnimation
tt11\ttvMiniSeries\tNo Year Mini\tNo Year Mini\t0\t\\N\t\\N\t\\N\tDrama
"""

RATINGS = """tconst\taverageRating\tnumVotes
tt01\t8.1\t50000
tt02\t7.0\t5000
tt03\t6.5\t3000
tt04\t8.7\t200000
tt05\t5.0\t9000
tt06\t6.0\t4000
tt07\t7.9\t500
tt08\t7.2\t400
tt09\t9.0\t30000
tt10\t7.6\t2500
tt11\t7.0\t2000
"""


@pytest.fixture
def raw_files(tmp_path):
    basics = tmp_path / "title.basics.tsv"
    ratings = tmp_path / "title.ratings.tsv"
    basics.write_text(BASICS, encoding="utf-8")
    ratings.write_text(RATINGS, encoding="utf-8")
    return basics, ratings


@pytest.fixture
def titles(raw_files):
    basics, ratings = raw_files
    return filter_titles(load_basics(basics), load_ratings(ratings))


def test_keeps_only_valid_titles(titles):
    assert sorted(titles["tconst"]) == ["tt01", "tt04", "tt08", "tt10"]


def test_removes_shorts_episodes_and_short_runtime(titles):
    for removed in ["tt02", "tt03", "tt09"]:
        assert removed not in set(titles["tconst"])


def test_removes_adult_and_reality(titles):
    assert "tt06" not in set(titles["tconst"])
    assert "tt05" not in set(titles["tconst"])


def test_vote_threshold_is_lower_for_recent_titles(titles):
    ids = set(titles["tconst"])
    assert "tt08" in ids   # 2026, 400 votes: kept
    assert "tt07" not in ids  # 2005, 500 votes: removed


def test_titles_with_quotes_are_read(titles):
    assert '"Quoted" Title' in set(titles["primaryTitle"])


def test_kind_column(titles):
    kinds = dict(zip(titles["tconst"], titles["kind"]))
    assert kinds["tt01"] == "movie"
    assert kinds["tt04"] == "series"


def test_build_saves_csv(raw_files, tmp_path):
    basics, ratings = raw_files
    out = tmp_path / "imdb_list.csv"
    build_imdb_list(basics, ratings, out)
    saved = pd.read_csv(out)
    assert len(saved) == 4


EPISODES = """tconst\tparentTconst\tseasonNumber\tepisodeNumber
tt21\ttt04\t1\t1
tt22\ttt04\t1\t2
tt23\ttt04\t2\t1
tt24\ttt04\t0\t1
tt25\ttt04\t\\N\t\\N
tt26\ttt99\t1\t1
"""
EPISODE_BASICS = BASICS + """tt21\ttvEpisode\tPilot\tPilot\t0\t2018\t\\N\t50\tCrime
tt22\ttvEpisode\tSecond\tSecond\t0\t2018\t\\N\t50\tCrime
tt23\ttvEpisode\tNew Season\tNew Season\t0\t2019\t\\N\t50\tCrime
tt24\ttvEpisode\tSpecial\tSpecial\t0\t2018\t\\N\t50\tCrime
"""


def test_load_episodes(tmp_path):
    from movies.data_pipeline import load_episodes
    (tmp_path / "e.tsv").write_text(EPISODES, encoding="utf-8")
    (tmp_path / "b.tsv").write_text(EPISODE_BASICS, encoding="utf-8")
    ratings = pd.DataFrame({"tconst": ["tt21", "tt23"], "averageRating": [8.0, 9.1], "numVotes": [500, 900]})
    eps = load_episodes(tmp_path / "e.tsv", tmp_path / "b.tsv", ratings, ["tt04"])
    assert list(eps["tconst"]) == ["tt21", "tt22", "tt23"]       # specials, unnumbered and other series dropped
    assert list(eps["title"]) == ["Pilot", "Second", "New Season"]
    assert eps.loc[2, "averageRating"] == 9.1 and pd.isna(eps.loc[1, "averageRating"])
