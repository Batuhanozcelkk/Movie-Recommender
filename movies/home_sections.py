"""Rows and lists shown on the browsing pages: Home, Movies, Series and Categories.

Owner: Member 5

"Best" lists use IMDb's weighted rating (the formula behind its Top 250):

    weighted = v / (v + m) * R  +  m / (v + m) * C

R = the title's rating, v = its number of votes, C = the average rating of
the list, m = WEIGHT_VOTES. A title with few votes is pulled toward the
average, so 9.4 from 30,000 votes no longer beats 8.6 from 2 million votes.
"""

import datetime
from urllib.parse import urlencode

import pandas as pd

WEIGHT_VOTES = 25000
TOP_RATED_MIN_VOTES = 25000
HOME_GENRES = ["Sci-Fi", "Thriller", "Comedy", "Drama", "Horror", "Animation"]
BROWSE_GENRES = ["Action", "Comedy", "Drama", "Thriller", "Horror", "Sci-Fi", "Crime",
                 "Romance", "Animation", "Mystery", "Fantasy", "Documentary"]
SORTS = {"rating": "Top rated", "popular": "Most popular", "newest": "Newest"}
BROWSE_SORTS = {**SORTS, "gems": "Hidden gems"}
KIND_NAMES = {"movie": "Movies", "series": "Series"}


def current_year() -> int:
    return datetime.date.today().year


def weighted_rating(df: pd.DataFrame, m: int = WEIGHT_VOTES) -> pd.Series:
    if df.empty:
        return pd.Series(dtype=float)
    votes, rating = df["numVotes"], df["averageRating"]
    return votes / (votes + m) * rating + m / (votes + m) * rating.mean()


def best(df: pd.DataFrame, n: int) -> pd.DataFrame:
    """The n best titles of df by weighted rating."""
    return df.assign(weighted=weighted_rating(df)).nlargest(n, "weighted")


def of_kind(titles: pd.DataFrame, kind: str | None) -> pd.DataFrame:
    return titles if kind is None else titles[titles["kind"] == kind]


def with_genre(titles: pd.DataFrame, genre: str) -> pd.DataFrame:
    return titles[titles["genres"].fillna("").str.split(",").map(lambda g: genre in g)]


# ---------- rows ----------

def trending_row(titles: pd.DataFrame, client=None, n: int = 20, kind: str | None = None) -> pd.DataFrame:
    """Trending titles from TMDB; without a key, the most voted titles of the last 2 years."""
    if client is not None and client.has_key:
        media = {"movie": "movie", "series": "tv"}.get(kind, "all")
        ids = [item["imdb_id"] for item in client.trending(media=media, limit=n * 2)]
        found = titles.set_index("tconst").reindex(ids).dropna(subset=["primaryTitle"])
        found = of_kind(found.reset_index(), kind)
        if not found.empty:
            return found.head(n)
    recent = of_kind(titles, kind)
    recent = recent[recent["startYear"] >= current_year() - 2]
    return recent.nlargest(n, "numVotes")


def most_popular(titles: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """Titles with the most IMDb votes of all time."""
    return titles.nlargest(n, "numVotes")


def top_rated(titles: pd.DataFrame, kind: str | None = None, years: int | None = 10,
              min_votes: int = TOP_RATED_MIN_VOTES, n: int = 20) -> pd.DataFrame:
    """Best rated titles (optionally of one kind) of the last `years` years, or all time if None."""
    pool = of_kind(titles, kind)
    pool = pool[pool["numVotes"] >= min_votes]
    if years:
        pool = pool[pool["startYear"] > current_year() - years]
    return best(pool, n)


def hidden_gems(titles: pd.DataFrame, min_rating: float = 7.5, min_votes: int = 1000,
                max_votes: int = TOP_RATED_MIN_VOTES, n: int = 20,
                seed: int | None = None) -> pd.DataFrame:
    """Highly rated titles with few votes, picked at random each visit."""
    pool = titles[(titles["averageRating"] >= min_rating)
                  & (titles["numVotes"] >= min_votes)
                  & (titles["numVotes"] < max_votes)]
    return pool.sample(n=min(n, len(pool)), random_state=seed)


def genre_row(titles: pd.DataFrame, genre: str, n: int = 20) -> pd.DataFrame:
    """Best titles of one genre (weighted rating, at least 10,000 votes)."""
    pool = with_genre(titles, genre)
    return best(pool[pool["numVotes"] >= 10000], n)


def browse_link(**params) -> str:
    """Address of the Browse all page with these filters (empty ones left out)."""
    return "/browse?" + urlencode({k: v for k, v in params.items() if v not in (None, "")})


def genre_link(genre: str, kind: str | None = None) -> str:
    return f"/categories/{genre}" + (f"?kind={kind}" if kind else "")


def _keep_filled(rows):
    return [(heading, row, link) for heading, row, link in rows if not row.empty]


def home_rows(titles: pd.DataFrame, client=None,
              seed: int | None = None) -> list[tuple[str, pd.DataFrame, str]]:
    """Home page rows as (heading, titles, "See all" link): movies and series together."""
    year = current_year()
    rows = [
        ("Trending Now", trending_row(titles, client), browse_link(sort="popular", year_from=year - 2)),
        ("Top Rated Movies – Last 10 Years", top_rated(titles, "movie"),
         browse_link(kind="movie", sort="rating", year_from=year - 9)),
        ("Top Rated Series – Last 10 Years", top_rated(titles, "series"),
         browse_link(kind="series", sort="rating", year_from=year - 9)),
        ("Hidden Gems", hidden_gems(titles, seed=seed), browse_link(sort="gems")),
    ]
    rows += [(genre, genre_row(titles, genre), genre_link(genre)) for genre in HOME_GENRES]
    return _keep_filled(rows)


def browse_rows(titles: pd.DataFrame, kind: str, client=None,
                seed: int | None = None) -> list[tuple[str, pd.DataFrame, str]]:
    """Movies page or Series page: the same kind of rows, for one kind only."""
    name, year = KIND_NAMES[kind], current_year()
    pool = of_kind(titles, kind)
    rows = [
        (f"Trending {name}", trending_row(titles, client, kind=kind),
         browse_link(kind=kind, sort="popular", year_from=year - 2)),
        (f"Most Popular {name}", most_popular(pool), browse_link(kind=kind, sort="popular")),
        ("Top Rated – Last 10 Years", top_rated(pool),
         browse_link(kind=kind, sort="rating", year_from=year - 9)),
        ("All-Time Best", top_rated(pool, years=None, min_votes=50000), browse_link(kind=kind, sort="rating")),
        ("Hidden Gems", hidden_gems(pool, seed=seed), browse_link(kind=kind, sort="gems")),
    ]
    rows += [(genre, genre_row(pool, genre), genre_link(genre, kind)) for genre in BROWSE_GENRES]
    return _keep_filled(rows)


# ---------- categories ----------

def genre_counts(titles: pd.DataFrame, min_titles: int = 100) -> list[tuple[str, int]]:
    """All genres in the data with how many titles each has, biggest first."""
    counts = titles["genres"].fillna("").str.split(",").explode().value_counts()
    return [(g, int(c)) for g, c in counts.items() if g and c >= min_titles]


def browse(titles: pd.DataFrame, kind: str | None = None, genre: str | None = None,
           year_from: int | None = None, year_to: int | None = None, min_rating: float | None = None,
           sort: str = "popular", page: int = 1, per_page: int = 60) -> tuple[pd.DataFrame, int]:
    """One page of the full catalogue with filters, and the number of matching titles."""
    pool = of_kind(titles, kind)
    if genre:
        pool = with_genre(pool, genre)
    if year_from:
        pool = pool[pool["startYear"] >= year_from]
    if year_to:
        pool = pool[pool["startYear"] <= year_to]
    if min_rating:
        pool = pool[pool["averageRating"] >= min_rating]

    if sort == "popular":
        pool = pool.sort_values("numVotes", ascending=False)
    elif sort == "newest":
        pool = pool[pool["numVotes"] >= 1000].sort_values(["startYear", "numVotes"], ascending=False)
    elif sort == "gems":
        pool = pool[(pool["averageRating"] >= 7.5) & (pool["numVotes"].between(1000, TOP_RATED_MIN_VOTES - 1))]
        pool = pool.sort_values(["averageRating", "numVotes"], ascending=False)
    else:   # "rating": weighted rating, enough votes for it to mean something
        pool = pool[pool["numVotes"] >= 5000]
        pool = pool.assign(weighted=weighted_rating(pool)).sort_values("weighted", ascending=False)
    start = (max(page, 1) - 1) * per_page
    return pool.iloc[start:start + per_page], len(pool)


def genre_page(titles: pd.DataFrame, genre: str, kind: str | None = None,
               sort: str = "rating", page: int = 1, per_page: int = 60) -> tuple[pd.DataFrame, int]:
    """One page of a genre listing and the total number of matching titles."""
    return browse(titles, kind=kind, genre=genre, sort=sort, page=page, per_page=per_page)
