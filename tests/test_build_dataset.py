import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import build_dataset  # noqa: E402


class FakeClient:
    """Answers like TMDB without using the network. 'tt_down' simulates a lost connection."""

    def __init__(self):
        self.asked = []
        self.last_error = None

    def find_by_imdb_id(self, tconst):
        self.asked.append(tconst)
        if tconst == "tt_down":
            self.last_error = "could not reach TMDB"
            return None
        self.last_error = None
        if tconst == "tt_missing":
            return None
        return {"overview": f"A long enough summary of {tconst} for the test.", "poster_path": f"/{tconst}.jpg"}


@pytest.fixture
def details_file(tmp_path, monkeypatch):
    path = tmp_path / "tmdb_details.csv"
    monkeypatch.setattr(build_dataset, "DETAILS_FILE", path)
    monkeypatch.setattr(build_dataset, "OUTPUT_FILE", tmp_path / "titles.csv")
    return path


def test_fetch_saves_and_resumes(details_file):
    client = FakeClient()
    build_dataset.fetch_details(client, ["tt1", "tt2", "tt_missing", "tt_down"], workers=2)
    saved = pd.read_csv(details_file, keep_default_na=False)
    assert set(saved["tconst"]) == {"tt1", "tt2", "tt_missing"}   # failed one is not saved

    client = FakeClient()
    build_dataset.fetch_details(client, ["tt1", "tt2", "tt_missing", "tt_down", "tt3"], workers=2)
    assert sorted(client.asked) == ["tt3", "tt_down"]               # only unfinished ones asked again


def test_build_final_keeps_titles_with_summary(details_file):
    build_dataset.fetch_details(FakeClient(), ["tt1", "tt_missing"], workers=1)
    imdb = pd.DataFrame({
        "tconst": ["tt1", "tt_missing"], "primaryTitle": ["One", "Missing"],
        "kind": ["movie", "movie"], "titleType": ["movie", "movie"], "startYear": [2020, 2021],
        "endYear": [None, None], "runtimeMinutes": [100, 90], "genres": ["Drama", "Comedy"],
        "averageRating": [7.0, 6.0], "numVotes": [5000, 4000],
    })
    titles = build_dataset.build_final(imdb)
    assert list(titles["tconst"]) == ["tt1"]
    assert titles.iloc[0]["poster"] == "/tt1.jpg"
    assert list(titles.columns) == build_dataset.APP_COLUMNS
