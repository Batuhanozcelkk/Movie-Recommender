"""Rows shown on the home page.

Owner: Member 5
"""

import datetime

import pandas as pd

TOP_RATED_MIN_VOTES = 25000
HOME_GENRES = ["Sci-Fi", "Thriller", "Comedy", "Drama", "Horror", "Animation"]


def current_year() -> int:
    return datetime.date.today().year


def trending_row(titles: pd.DataFrame, client=None, n: int = 20) -> pd.DataFrame:
    """Trending titles from TMDB; without a key, the most voted titles of the last 2 years."""
    if client is not None and client.has_key:
        ids = [item["imdb_id"] for item in client.trending(limit=n * 2)]
        found = titles.set_index("tconst").reindex(ids).dropna(subset=["primaryTitle"])
        if not found.empty:
            return found.reset_index().head(n)
    recent = titles[titles["startYear"] >= current_year() - 2]
    return recent.nlargest(n, "numVotes")


def top_rated(titles: pd.DataFrame, kind: str, years: int = 10,
              min_votes: int = TOP_RATED_MIN_VOTES, n: int = 20) -> pd.DataFrame:
    """Best rated movies or series of the last `years` years."""
    pool = titles[(titles["kind"] == kind)
                  & (titles["startYear"] > current_year() - years)
                  & (titles["numVotes"] >= min_votes)]
    return pool.sort_values(["averageRating", "numVotes"], ascending=False).head(n)


def hidden_gems(titles: pd.DataFrame, min_rating: float = 7.5, min_votes: int = 1000,
                max_votes: int = TOP_RATED_MIN_VOTES, n: int = 20,
                seed: int | None = None) -> pd.DataFrame:
    """Highly rated titles with few votes, picked at random each visit."""
    pool = titles[(titles["averageRating"] >= min_rating)
                  & (titles["numVotes"] >= min_votes)
                  & (titles["numVotes"] < max_votes)]
    return pool.sample(n=min(n, len(pool)), random_state=seed)


def genre_row(titles: pd.DataFrame, genre: str, n: int = 20) -> pd.DataFrame:
    """Well rated, well known titles of one genre."""
    pool = titles[titles["genres"].fillna("").str.contains(genre, regex=False)
                  & (titles["numVotes"] >= 10000)]
    return pool.sort_values("averageRating", ascending=False).head(n)


def home_rows(titles: pd.DataFrame, client=None, seed: int | None = None) -> list[tuple[str, pd.DataFrame]]:
    """All home page rows in display order as (heading, titles). Empty rows are skipped."""
    rows = [
        ("Trending Now", trending_row(titles, client)),
        ("Top Rated Movies – Last 10 Years", top_rated(titles, "movie")),
        ("Top Rated Series – Last 10 Years", top_rated(titles, "series")),
        ("Hidden Gems", hidden_gems(titles, seed=seed)),
    ]
    rows += [(genre, genre_row(titles, genre)) for genre in HOME_GENRES]
    return [(heading, row) for heading, row in rows if not row.empty]
