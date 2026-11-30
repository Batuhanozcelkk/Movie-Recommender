"""Loading and filtering the IMDb datasets.

Owner: Member 1

Keeps only feature films (60+ minutes), TV series and mini-series.
Removes adult titles, shorts, reality TV, game shows, talk shows and news,
and titles with too few votes (lower threshold for very recent titles).
"""

import pandas as pd

KEPT_TYPES = ["movie", "tvSeries", "tvMiniSeries"]
UNWANTED_GENRES = ["Reality-TV", "Game-Show", "Talk-Show", "News", "Short", "Adult"]


def load_basics(path: str) -> pd.DataFrame:
    """Read title.basics.tsv.gz and return the columns we need."""
    raise NotImplementedError


def load_ratings(path: str) -> pd.DataFrame:
    """Read title.ratings.tsv.gz (tconst, averageRating, numVotes)."""
    raise NotImplementedError


def filter_titles(basics: pd.DataFrame, ratings: pd.DataFrame,
                  min_votes: int = 1000, min_votes_recent: int = 300,
                  recent_from_year: int = 2025, min_runtime: int = 60) -> pd.DataFrame:
    """Merge basics with ratings and apply all filters described above."""
    raise NotImplementedError
