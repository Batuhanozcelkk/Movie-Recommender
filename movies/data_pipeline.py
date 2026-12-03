"""Loading and filtering the IMDb datasets.

Owner: Member 1

Keeps only feature films (60+ minutes), TV series and mini-series.
Removes adult titles, shorts, reality TV, game shows, talk shows and news,
and titles with too few votes (lower threshold for very recent titles).
"""

import pandas as pd

KEPT_TYPES = ["movie", "tvSeries", "tvMiniSeries"]
UNWANTED_GENRES = ["Reality-TV", "Game-Show", "Talk-Show", "News", "Short", "Adult"]

BASICS_COLUMNS = ["tconst", "titleType", "primaryTitle", "isAdult",
                  "startYear", "endYear", "runtimeMinutes", "genres"]


def load_basics(path: str, types: list[str] | None = KEPT_TYPES,
                chunk_size: int = 500_000) -> pd.DataFrame:
    """Read title.basics.tsv(.gz) and return the columns we need.

    The real file has over 11 million rows (mostly TV episodes), so it is
    read in chunks and only the wanted title types are kept from each chunk.
    This keeps memory use low. IMDb writes missing values as the two characters \\N.
    """
    chunks = pd.read_csv(path, sep="\t", na_values="\\N", dtype=str, usecols=BASICS_COLUMNS,
                         quoting=3,  # titles may contain quote characters
                         chunksize=chunk_size)
    df = pd.concat(chunk[chunk["titleType"].isin(types)] if types else chunk
                   for chunk in chunks)
    for col in ["startYear", "endYear", "runtimeMinutes"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["isAdult"] = df["isAdult"] == "1"
    return df


def load_ratings(path: str) -> pd.DataFrame:
    """Read title.ratings.tsv(.gz): tconst, averageRating, numVotes."""
    return pd.read_csv(path, sep="\t", dtype={"tconst": str,
                                              "averageRating": float,
                                              "numVotes": int})


def filter_titles(basics: pd.DataFrame, ratings: pd.DataFrame,
                  min_votes: int = 1000, min_votes_recent: int = 300,
                  recent_from_year: int = 2025, min_runtime: int = 60) -> pd.DataFrame:
    """Merge basics with ratings and apply all filters described above."""
    df = basics[basics["titleType"].isin(KEPT_TYPES) & ~basics["isAdult"]]
    df = df.merge(ratings, on="tconst", how="inner")

    # feature films only: series have no fixed runtime, so the rule is only for movies
    is_movie = df["titleType"] == "movie"
    df = df[~is_movie | (df["runtimeMinutes"] >= min_runtime)]

    genres = df["genres"].fillna("")
    df = df[~genres.str.contains("|".join(UNWANTED_GENRES), regex=True)]

    # new titles have had less time to collect votes
    recent = df["startYear"] >= recent_from_year
    needed = recent.map({True: min_votes_recent, False: min_votes})
    df = df[df["numVotes"] >= needed]

    df = df.dropna(subset=["startYear"])
    df["startYear"] = df["startYear"].astype(int)
    df["kind"] = df["titleType"].map(lambda t: "movie" if t == "movie" else "series")
    return df.drop(columns=["isAdult"]).reset_index(drop=True)


def build_imdb_list(basics_path: str, ratings_path: str, out_path: str | None = None,
                    **filter_options) -> pd.DataFrame:
    """Load both files, filter them and optionally save the result as CSV."""
    titles = filter_titles(load_basics(basics_path), load_ratings(ratings_path), **filter_options)
    if out_path:
        titles.to_csv(out_path, index=False)
    return titles


# ---------- episodes of the kept series ----------

EPISODE_COLUMNS = ["parentTconst", "seasonNumber", "episodeNumber", "tconst",
                   "title", "year", "averageRating", "numVotes"]


def load_episodes(episode_path: str, basics_path: str, ratings: pd.DataFrame,
                  series_ids, chunk_size: int = 1_000_000) -> pd.DataFrame:
    """All numbered episodes of the given series, with title, year and IMDb rating.

    title.episode links each episode to its series. Episode names and years are
    in title.basics, which is read in chunks keeping only the episodes we need
    (the file has about 9 million episodes in total).
    """
    series_ids = set(series_ids)
    links = pd.concat(
        chunk[chunk["parentTconst"].isin(series_ids)]
        for chunk in pd.read_csv(episode_path, sep="\t", na_values="\\N", dtype=str,
                                 quoting=3, chunksize=chunk_size))
    for col in ["seasonNumber", "episodeNumber"]:
        links[col] = pd.to_numeric(links[col], errors="coerce")
    links = links.dropna(subset=["seasonNumber", "episodeNumber"])
    links = links[links["seasonNumber"] > 0]   # season 0 = specials

    wanted = set(links["tconst"])
    names = pd.concat(
        chunk[chunk["tconst"].isin(wanted)]
        for chunk in pd.read_csv(basics_path, sep="\t", na_values="\\N", dtype=str, quoting=3,
                                 usecols=["tconst", "primaryTitle", "startYear"],
                                 chunksize=chunk_size))
    names = names.rename(columns={"primaryTitle": "title", "startYear": "year"})
    names["year"] = pd.to_numeric(names["year"], errors="coerce")

    episodes = (links.merge(names, on="tconst", how="left")
                     .merge(ratings, on="tconst", how="left"))
    episodes[["seasonNumber", "episodeNumber"]] = episodes[["seasonNumber", "episodeNumber"]].astype(int)
    return (episodes[EPISODE_COLUMNS]
            .sort_values(["parentTconst", "seasonNumber", "episodeNumber"])
            .reset_index(drop=True))
