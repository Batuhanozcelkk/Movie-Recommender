"""Text-based recommendation engine.

Owner: Member 3

Each title's summary is turned into a sentence embedding once and saved.
A user's description is embedded the same way, compared with every title
using cosine similarity, and the best matches are re-ranked with the IMDb
rating so that relevant *and* good titles come first.
"""

import pandas as pd

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


class Recommender:
    def __init__(self, titles: pd.DataFrame, model_name: str = MODEL_NAME):
        self.titles = titles
        self.model_name = model_name
        self.embeddings = None

    def build_embeddings(self) -> None:
        """Compute embeddings for all summaries."""
        raise NotImplementedError

    def save_embeddings(self, path: str) -> None:
        raise NotImplementedError

    def load_embeddings(self, path: str) -> None:
        raise NotImplementedError

    def recommend(self, query: str, filters=None, k: int = 10) -> pd.DataFrame:
        """Return the k best titles for the query after applying filters."""
        raise NotImplementedError
