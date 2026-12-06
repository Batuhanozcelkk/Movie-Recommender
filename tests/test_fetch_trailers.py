import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import fetch_trailers  # noqa: E402


class FakeClient:
    def __init__(self, offline=()):
        self.asked, self.offline = [], set(offline)

    def trailer_for(self, tconst, kind):
        self.asked.append(tconst)
        if tconst in self.offline:
            raise ConnectionError("could not reach TMDB")
        return None if tconst == "tt_none" else f"key_{tconst}"


def test_fetch_saves_and_resumes(tmp_path):
    path = tmp_path / "trailers.csv"
    titles = pd.DataFrame({"tconst": ["tt1", "tt_none", "tt_off"], "kind": ["movie", "series", "movie"]})

    found, failed = fetch_trailers.fetch_trailers(FakeClient(offline=["tt_off"]), titles, workers=2, path=path)
    assert (found, failed) == (1, 1)
    saved = pd.read_csv(path, keep_default_na=False).set_index("tconst")["trailer"].to_dict()
    assert saved == {"tt1": "key_tt1", "tt_none": ""}            # failed one is not saved

    client = FakeClient()
    fetch_trailers.fetch_trailers(client, titles, workers=2, path=path)
    assert client.asked == ["tt_off"]                            # only the unfinished one again
