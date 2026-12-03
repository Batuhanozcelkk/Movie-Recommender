"""Facts about a series and its episodes for the detail page.

Owner: Member 2 (uses the TMDB client)

Two sources are combined:
- IMDb (episodes.csv.gz, works offline): seasons, episode names, years,
  IMDb rating and votes of every episode, and the end year of the series.
- TMDB (only when an API key is set, fetched when a page is opened and
  then kept in memory): exact status (returning / ended / canceled), the
  next announced episode, and each episode's description, air date and image.
"""

import datetime
import math
from pathlib import Path

import pandas as pd

from movies.tmdb_client import poster_url

STATUS_TEXT = {
    "Returning Series": "Ongoing",
    "In Production": "Ongoing",
    "Ended": "Ended",
    "Canceled": "Canceled",
    "Planned": "Announced",
    "Pilot": "Pilot only",
}


def _number(value):
    """A plain number, or None for missing values (NaN)."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return value


class SeriesInfo:
    def __init__(self, episodes: pd.DataFrame | None, client=None):
        self.episodes = episodes if episodes is not None else pd.DataFrame(
            columns=["parentTconst", "seasonNumber", "episodeNumber", "tconst",
                     "title", "year", "averageRating", "numVotes"])
        self._by_series = {k: g for k, g in self.episodes.groupby("parentTconst")}
        self.client = client
        self._tmdb_ids: dict[str, int | None] = {}

    @classmethod
    def from_file(cls, path: Path, client=None) -> "SeriesInfo":
        episodes = pd.read_csv(path) if Path(path).exists() else None
        return cls(episodes, client)

    # ---------- TMDB (optional) ----------

    def _tmdb_id(self, tconst: str) -> int | None:
        if self.client is None or not self.client.has_key:
            return None
        if tconst not in self._tmdb_ids:
            found = self.client.find_by_imdb_id(tconst)
            self._tmdb_ids[tconst] = found["tmdb_id"] if found and found.get("media") == "tv" else None
        return self._tmdb_ids[tconst]

    def _tmdb_details(self, tconst: str) -> dict:
        tmdb_id = self._tmdb_id(tconst)
        return (self.client.tv_details(tmdb_id) or {}) if tmdb_id else {}

    # ---------- summary line ----------

    def summary(self, row) -> dict:
        """Seasons, episodes, years and status of one series (a row of titles.csv)."""
        tconst = row["tconst"]
        own = self._by_series.get(tconst)
        details = self._tmdb_details(tconst)
        start, end = _number(row.get("startYear")), _number(row.get("endYear"))

        seasons = details.get("number_of_seasons") or (own["seasonNumber"].nunique() if own is not None else None)
        episodes = details.get("number_of_episodes") or (len(own) if own is not None else None)

        status = STATUS_TEXT.get(details.get("status"))
        if status is None and "endYear" in row.index:   # no TMDB answer: use the IMDb end year
            if row.get("titleType") == "tvMiniSeries":
                status = "Miniseries"
            else:
                status = "Ended" if end else "Ongoing"
        if status == "Ongoing":
            end = None   # e.g. a series that IMDb lists as ended but has been brought back
        if status in ("Ended", "Canceled") and not end and details.get("last_air_date"):
            end = int(details["last_air_date"][:4])

        if not status:
            years = f"{int(start)}"          # end unknown (e.g. demo data without end years)
        elif end:
            years = f"{int(start)}–{int(end)}" if end != start else f"{int(start)}"
        elif status in ("Ended", "Canceled", "Miniseries"):
            years = f"{int(start)}"          # finished, but the last year is unknown
        else:
            years = f"{int(start)}–"
        next_episode = details.get("next_episode_to_air") or {}
        return {
            "seasons": seasons,
            "episodes": episodes,
            "years": years,
            "status": status,
            "next_air_date": next_episode.get("air_date"),
            "season_numbers": sorted(own["seasonNumber"].unique().tolist()) if own is not None else
                              list(range(1, (seasons or 0) + 1)),
        }

    # ---------- one season ----------

    def season(self, tconst: str, number: int) -> list[dict]:
        """The episodes of one season, IMDb data merged with TMDB descriptions."""
        own = self._by_series.get(tconst)
        rows = own[own["seasonNumber"] == number] if own is not None else self.episodes.iloc[0:0]
        tmdb_id = self._tmdb_id(tconst)
        extra = {e["episode_number"]: e for e in self.client.tv_season(tmdb_id, number)} if tmdb_id else {}

        numbers = sorted(set(rows["episodeNumber"]) | set(extra))
        by_number = {int(r["episodeNumber"]): r for _, r in rows.iterrows()}
        today = datetime.date.today().isoformat()
        result = []
        for n in numbers:
            imdb, tmdb = by_number.get(n), extra.get(n, {})
            rating = _number(imdb["averageRating"]) if imdb is not None else None
            votes = _number(imdb["numVotes"]) if imdb is not None else None
            air_date = tmdb.get("air_date")
            result.append({
                "number": n,
                "title": tmdb.get("name") or (imdb["title"] if imdb is not None else f"Episode {n}"),
                "overview": tmdb.get("overview") or "",
                "air_date": air_date or (str(int(imdb["year"])) if imdb is not None and _number(imdb["year"]) else ""),
                "upcoming": bool(air_date and air_date > today),
                "rating": f"{rating:.1f}" if rating else None,
                "rating_value": rating or 0,
                "votes": f"{int(votes):,}" if votes else None,
                "image": poster_url(tmdb.get("still_path"), "w300"),
            })
        add_bar_heights(result)
        return result


def add_bar_heights(episodes: list[dict]) -> None:
    """Bar height (%) for the rating chart, scaled between the season's lowest and
    highest rating so that differences between episodes are visible."""
    ratings = [e["rating_value"] for e in episodes if e["rating_value"]]
    if not ratings:
        return
    low, high = min(ratings) - 0.3, max(ratings)
    for e in episodes:
        r = e["rating_value"]
        e["bar"] = round(15 + 85 * (r - low) / (high - low)) if r else 4
