"""Rows shown on the home page.

Owner: Member 5
"""

import pandas as pd


def trending_row(titles: pd.DataFrame, client=None, n: int = 20) -> pd.DataFrame:
    """Trending titles from TMDB; without a key, the most voted recent titles."""
    raise NotImplementedError


def top_rated(titles: pd.DataFrame, title_type: str, years: int = 10,
              min_votes: int = 25000, n: int = 20) -> pd.DataFrame:
    """Best rated movies or series of the last `years` years."""
    raise NotImplementedError


def hidden_gems(titles: pd.DataFrame, min_rating: float = 7.5, min_votes: int = 1000,
                max_votes: int = 25000, n: int = 20, seed: int | None = None) -> pd.DataFrame:
    """Highly rated titles with few votes, picked at random each visit."""
    raise NotImplementedError


def genre_row(titles: pd.DataFrame, genre: str, n: int = 20) -> pd.DataFrame:
    """Well rated titles of one genre."""
    raise NotImplementedError
