import pandas as pd

from movies.series_info import SeriesInfo

EPISODES = pd.DataFrame({
    "parentTconst": ["tt1"] * 5,
    "seasonNumber": [1, 1, 1, 2, 2],
    "episodeNumber": [1, 2, 3, 1, 2],
    "tconst": ["e11", "e12", "e13", "e21", "e22"],
    "title": ["Pilot", "Two", "Three", "Back", "Next"],
    "year": [2019, 2019, 2019, 2022, None],
    "averageRating": [8.1, 8.4, 9.0, 8.8, None],
    "numVotes": [5000, 4000, 7000, 3000, None],
})


def series_row(**extra):
    row = {"tconst": "tt1", "titleType": "tvSeries", "startYear": 2019, "endYear": None}
    row.update(extra)
    return pd.Series(row)


class FakeTMDB:
    has_key = True

    def __init__(self, status="Returning Series"):
        self.status = status

    def find_by_imdb_id(self, imdb_id):
        return {"tmdb_id": 42, "media": "tv"}

    def tv_details(self, tmdb_id):
        return {"status": self.status, "number_of_seasons": 2, "number_of_episodes": 5,
                "last_air_date": "2024-03-01", "next_episode_to_air": {"air_date": "2099-01-01"}}

    def tv_season(self, tmdb_id, season):
        if season != 2:
            return []
        return [{"episode_number": 1, "name": "Back Again", "overview": "No spoilers here.",
                 "air_date": "2022-02-01", "still_path": "/still.jpg"},
                {"episode_number": 2, "name": "Next", "overview": "", "air_date": "2099-01-01"}]


def test_offline_summary_from_imdb():
    info = SeriesInfo(EPISODES).summary(series_row())
    assert (info["seasons"], info["episodes"], info["status"], info["years"]) == (2, 5, "Ongoing", "2019–")
    assert info["season_numbers"] == [1, 2]

    ended = SeriesInfo(EPISODES).summary(series_row(endYear=2023))
    assert (ended["status"], ended["years"]) == ("Ended", "2019–2023")


def test_tmdb_status_wins_and_canceled_gets_end_year():
    info = SeriesInfo(EPISODES, FakeTMDB("Canceled")).summary(series_row())
    assert info["status"] == "Canceled" and info["years"] == "2019–2024"
    ongoing = SeriesInfo(EPISODES, FakeTMDB()).summary(series_row(endYear=2020))
    assert ongoing["status"] == "Ongoing" and ongoing["years"] == "2019–"   # revived series
    assert ongoing["next_air_date"] == "2099-01-01"


def test_no_status_without_end_year_column():
    row = pd.Series({"tconst": "tt1", "titleType": "tvSeries", "startYear": 2019})
    assert SeriesInfo(EPISODES).summary(row)["status"] is None


def test_season_offline_and_with_tmdb():
    offline = SeriesInfo(EPISODES).season("tt1", 1)
    assert [e["title"] for e in offline] == ["Pilot", "Two", "Three"]
    assert offline[2]["rating"] == "9.0" and offline[0]["votes"] == "5,000"

    merged = SeriesInfo(EPISODES, FakeTMDB()).season("tt1", 2)
    assert merged[0]["title"] == "Back Again" and merged[0]["overview"] == "No spoilers here."
    assert merged[0]["image"] == "/img/w300/still.jpg"
    assert merged[1]["rating"] is None and merged[1]["upcoming"] is True


def test_unknown_series_has_no_episodes():
    assert SeriesInfo(EPISODES).season("tt999", 1) == []


def test_bar_heights_show_differences():
    season = SeriesInfo(EPISODES).season("tt1", 1)          # ratings 8.1, 8.4, 9.0
    bars = [e["bar"] for e in season]
    assert bars == sorted(bars) and bars[0] >= 15 and bars[-1] == 100
