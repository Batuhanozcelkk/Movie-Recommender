"""Personal recommendations from a taste profile (the "For You" lists).

Owner: Member 3

Each title gets four scores between 0 and 1 and they are mixed:
  story    40%  how close its summary is to the favourite titles
                (cosine similarity to the average of their vectors)
  genres   30%  how well its genres match the quiz's genre points
  quality  20%  IMDb weighted rating
  fit      10%  era, movie length and series length the viewer asked for
Titles of avoided genres, the wrong kind and the favourites themselves are
left out before scoring.
"""

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from movies.home_sections import weighted_rating

WEIGHTS = {"story": 0.40, "genres": 0.30, "quality": 0.20, "fit": 0.10}
ERA_YEARS = {"classic": (None, 1999), "modern": (2000, 2019), "recent": (2018, None)}
POPULARITY_VOTES = {"mainstream": (50000, None), "balanced": (5000, None), "hidden": (1000, 50000)}
RUNTIME_MINUTES = {"short": (None, 100), "medium": (95, 140), "long": (150, None)}


def _between(values: pd.Series, low, high) -> pd.Series:
    ok = pd.Series(True, index=values.index)
    if low is not None:
        ok &= values >= low
    if high is not None:
        ok &= values <= high
    return ok


def _base_pool(titles: pd.DataFrame, taste: dict, exclude=()) -> pd.DataFrame:
    prefs = taste["prefs"]
    pool = titles
    if prefs.get("kind"):
        pool = pool[pool["kind"] == prefs["kind"]]
    if taste["avoid"]:
        genre_lists = pool["genres"].fillna("").str.split(",")
        avoid = set(taste["avoid"])
        pool = pool[~genre_lists.map(lambda g: bool(avoid & set(g)))]
    if exclude:
        pool = pool[~pool["tconst"].isin(exclude)]
    return pool


# ---------- quiz step: pick 3 favourite titles ----------

def favorite_candidates(titles: pd.DataFrame, taste: dict, genres: list[str],
                        page: int = 0, per_page: int = 24) -> pd.DataFrame:
    """Well-known titles from the picked genres to choose favourites from.

    Titles are taken in turns from each picked genre, so every genre is shown.
    `page` gives the next set ("Show others"); it wraps around at the end.
    """
    pool = _base_pool(titles, taste)
    pool = pool[pool["numVotes"] >= 20000]
    era = ERA_YEARS.get(taste["prefs"].get("era"))
    if era:
        in_era = pool[_between(pool["startYear"], *era)]
        if len(in_era) >= per_page * 2:
            pool = in_era
    pool = pool.sort_values("numVotes", ascending=False)

    genre_lists = pool["genres"].fillna("").str.split(",")
    queues = [list(pool.index[genre_lists.map(lambda g, genre=genre: genre in g)]) for genre in genres]
    order, seen = [], set()
    for position in range(max((len(q) for q in queues), default=0)):
        for queue in queues:
            if position < len(queue) and queue[position] not in seen:
                seen.add(queue[position])
                order.append(queue[position])
    if not order:
        order = list(pool.index)
    pages = max(len(order) // per_page, 1)
    start = (page % pages) * per_page
    return pool.loc[order[start:start + per_page]]


# ---------- personal recommendations ----------

def _story_scores(recommender, pool_positions: np.ndarray, favorite_positions: list[int]) -> np.ndarray:
    if not favorite_positions or recommender.vectors is None:
        return np.zeros(len(pool_positions))
    centre = np.asarray(recommender.vectors[favorite_positions].mean(axis=0)).reshape(1, -1)
    return cosine_similarity(centre, recommender.vectors[pool_positions])[0]


def _scale(values) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    top = values.max() if len(values) else 0
    return values / top if top > 0 else values


def recommend_for(profile: dict, titles: pd.DataFrame, recommender,
                  k: int = 20, offset: int = 0, watched=()) -> pd.DataFrame:
    """The best titles for a profile that has finished the quiz.
    Favourites and titles already marked as watched are never suggested."""
    taste, favorites = profile["taste"], profile["favorites"] or []
    prefs = taste["prefs"]
    pool = _base_pool(titles, taste, exclude=list(favorites) + list(watched))
    low, high = POPULARITY_VOTES.get(prefs.get("popularity"), (5000, None))
    pool = pool[_between(pool["numVotes"], low, high)]
    if taste["prefs"].get("popularity") == "hidden":
        pool = pool[pool["averageRating"] >= 7.0]
    if prefs.get("min_rating"):
        pool = pool[pool["averageRating"] >= prefs["min_rating"]]
    if pool.empty:
        return pool

    positions = {t: i for i, t in enumerate(titles["tconst"])}
    pool_positions = np.array([positions[t] for t in pool["tconst"]])
    favorite_positions = [positions[t] for t in favorites if t in positions]
    story = _scale(np.clip(_story_scores(recommender, pool_positions, favorite_positions), 0, None))

    genre_points = taste["genres"]
    genre_lists = pool["genres"].fillna("").str.split(",")
    genres = _scale([sum(genre_points.get(g, 0) for g in gl) / len(gl) ** 0.5 for gl in genre_lists])

    quality = np.clip((weighted_rating(pool).to_numpy() - 5) / 4, 0, 1)

    fit = np.ones(len(pool))
    era = ERA_YEARS.get(prefs.get("era"))
    if era:
        fit *= np.where(_between(pool["startYear"], *era), 1.0, 0.3)
    runtime = RUNTIME_MINUTES.get(prefs.get("runtime"))
    if runtime:
        is_movie = (pool["kind"] == "movie").to_numpy()
        fits = _between(pool["runtimeMinutes"].fillna(110), *runtime).to_numpy()
        fit *= np.where(is_movie & ~fits, 0.5, 1.0)
    length = prefs.get("series_length")
    if length:
        wanted = "tvMiniSeries" if length == "mini" else "tvSeries"
        is_series = (pool["kind"] == "series").to_numpy()
        fit *= np.where(is_series & (pool["titleType"].to_numpy() != wanted), 0.5, 1.0)

    score = (WEIGHTS["story"] * story + WEIGHTS["genres"] * genres
             + WEIGHTS["quality"] * quality + WEIGHTS["fit"] * fit)
    return pool.assign(score=score).nlargest(offset + k, "score").iloc[offset:]
