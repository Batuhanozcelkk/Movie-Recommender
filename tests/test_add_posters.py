import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from add_posters import add_posters  # noqa: E402


class FakeClient:
    """Stands in for TMDBClient so tests never call the real API."""
    has_key = True

    def __init__(self):
        self.searched = []

    def find_by_imdb_id(self, imdb_id):
        return {"poster_path": f"/{imdb_id}.jpg"}

    def search(self, title, year=None, kind="movie"):
        self.searched.append(title)
        return None if title == "Unknown" else {"poster_path": f"/{title}.jpg"}


def test_add_posters(tmp_path):
    path = tmp_path / "titles.csv"
    pd.DataFrame({
        "tconst": ["tt001", "demo002", "demo003", "demo004"],
        "primaryTitle": ["Real Id", "Moon", "Unknown", "Has Poster"],
        "kind": ["movie", "movie", "series", "movie"],
        "startYear": [2000, 2009, 2020, 2010],
        "poster": [None, None, None, "/keep.jpg"],
    }).to_csv(path, index=False)

    client = FakeClient()
    assert add_posters(path, client) == 2
    saved = pd.read_csv(path)
    assert list(saved["poster"].fillna("")) == ["/tt001.jpg", "/Moon.jpg", "", "/keep.jpg"]
    assert "Has Poster" not in client.searched   # rows with posters are skipped
