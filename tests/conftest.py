import pandas as pd
import pytest
from pathlib import Path

SAMPLE = Path(__file__).parent.parent / "data" / "sample" / "titles_sample.csv"


@pytest.fixture(scope="session")
def titles():
    df = pd.read_csv(SAMPLE)
    df["overview"] = df["overview"].fillna("")
    return df
