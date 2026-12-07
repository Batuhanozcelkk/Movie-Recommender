import pandas as pd

from movies.search import TitleSearch, normalise

TITLES = pd.DataFrame({
    "tconst": ["t1", "t2", "t3", "t4", "t5", "t6"],
    "primaryTitle": ["Breaking Bad", "Interstellar", "The Office", "Office Space", "Shōgun", "Bad Boys"],
    "numVotes": [2_000_000, 2_200_000, 700_000, 280_000, 200_000, 260_000],
})


def names(df):
    return list(df["primaryTitle"])


def test_normalise():
    assert normalise("Shōgun!") == "shogun"
    assert normalise("Spider-Man: No Way Home") == "spider man no way home"
    assert normalise("Şahsiyet") == "sahsiyet"


def test_exact_partial_and_typos():
    s = TitleSearch(TITLES)
    assert names(s.search("breaking bad"))[0] == "Breaking Bad"
    assert names(s.search("brekaing bad"))[0] == "Breaking Bad"     # typo
    assert names(s.search("interst"))[0] == "Interstellar"           # unfinished word
    assert names(s.search("shogun")) == ["Shōgun"]                   # accents ignored


def test_leading_article_and_empty():
    s = TitleSearch(TITLES)
    assert names(s.search("office"))[0] == "The Office"
    assert s.search("").empty and s.search("qqqqzzzz").empty
