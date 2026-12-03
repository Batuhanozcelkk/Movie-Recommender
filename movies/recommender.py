"""Text-based recommendation engine.

Owner: Member 3

Each title's text (title, genres, summary) is turned into a vector once.
A user's description is turned into a vector the same way and compared
with every title using cosine similarity. The best matches are then
re-ranked with the IMDb rating so relevant *and* good titles come first.

Two ways to make the vectors:
- "embedding": a multilingual sentence-transformers model (understands
  meaning, works for Turkish and English). Used when the library is installed.
- "tfidf": scikit-learn TF-IDF word weights. Simple fallback that needs no
  model download, used for quick tests.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
CANDIDATES = 30          # how many best matches are re-ranked with the rating
RATING_WEIGHT = 0.2      # share of the final score that comes from the rating


def title_text(row) -> str:
    """The text that describes one title."""
    genres = str(row.get("genres") or "").replace(",", ", ")
    return f"{row['primaryTitle']}. {genres}. {row.get('overview') or ''}"


class Recommender:
    def __init__(self, titles: pd.DataFrame, method: str = "auto", model_name: str = MODEL_NAME):
        self.titles = titles.reset_index(drop=True)
        self.model_name = model_name
        self.method = self._choose_method(method)
        self.model = None
        self.vectorizer = None
        self.vectors = None

    @staticmethod
    def _choose_method(method: str) -> str:
        if method != "auto":
            return method
        try:
            import sentence_transformers  # noqa: F401
            return "embedding"
        except ImportError:
            return "tfidf"

    def build(self) -> None:
        """Compute vectors for all titles."""
        texts = [title_text(row) for _, row in self.titles.iterrows()]
        if self.method == "embedding":
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_name)
            self.vectors = self.model.encode(texts, normalize_embeddings=True,
                                             show_progress_bar=len(texts) > 1000)
        else:
            self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2),
                                              sublinear_tf=True)
            self.vectors = self.vectorizer.fit_transform(texts)

    def save_embeddings(self, path) -> None:
        """Save the vectors with the title ids they belong to (float16 halves the file size)."""
        np.savez_compressed(path, vectors=np.asarray(self.vectors, dtype=np.float16),
                            ids=self.titles["tconst"].to_numpy(dtype=str), model=self.model_name)

    def load_embeddings(self, path) -> bool:
        """Load saved vectors if they were made by the same model for exactly these titles."""
        try:
            saved = np.load(path)
        except (OSError, ValueError):
            return False
        same_titles = list(saved["ids"]) == list(self.titles["tconst"])
        if not same_titles or str(saved["model"]) != self.model_name:
            return False
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(self.model_name)
        self.vectors = saved["vectors"].astype(np.float32)
        return True

    def load_or_build(self, cache_path=None) -> str:
        """Use saved embeddings when possible, otherwise compute (and save) them.

        Computing embeddings for ~70,000 summaries takes 20-40 minutes on a laptop,
        so they are saved after the first run. TF-IDF is fast and never cached.
        Returns "loaded" or "built".
        """
        if self.method == "embedding" and cache_path and self.load_embeddings(cache_path):
            return "loaded"
        self.build()
        if self.method == "embedding" and cache_path:
            self.save_embeddings(cache_path)
        return "built"

    def _query_vector(self, query: str):
        if self.method == "embedding":
            return self.model.encode([query], normalize_embeddings=True)
        return self.vectorizer.transform([query])

    def similarities(self, query: str) -> np.ndarray:
        if self.vectors is None:
            self.build()
        return cosine_similarity(self._query_vector(query), self.vectors)[0]

    def recommend(self, query: str, filters=None, k: int = 10,
                  exclude: list[str] | None = None) -> pd.DataFrame:
        """Return the k best titles for the query after applying filters.

        With an empty query, the best rated titles that pass the filters are returned.
        """
        mask = apply_filters(self.titles, filters)
        if exclude:
            mask &= ~self.titles["tconst"].isin(exclude)
        pool = self.titles[mask].copy()
        if pool.empty:
            return pool

        if not query.strip():
            pool["score"] = pool["averageRating"] / 10
            return pool.sort_values(["averageRating", "numVotes"], ascending=False).head(k)

        pool["similarity"] = self.similarities(query)[mask.to_numpy()]
        matched = pool[pool["similarity"] > 0]
        if matched.empty:
            # no title shares meaning/words with the query: fall back to the best rated ones
            pool["score"] = pool["averageRating"] / 10
            return pool.sort_values(["averageRating", "numVotes"], ascending=False).head(k)
        best = matched.nlargest(CANDIDATES, "similarity")
        best["score"] = ((1 - RATING_WEIGHT) * best["similarity"] / best["similarity"].max()
                         + RATING_WEIGHT * best["averageRating"] / 10)
        return best.sort_values("score", ascending=False).head(k)

    def similar_to(self, tconst: str, k: int = 10) -> pd.DataFrame:
        """Titles similar to one title (used on the "More like this" row).

        Unlike a free-text search, here we know a lot about the starting title,
        so the score mixes three things:
          - story similarity: the title's own vector compared with all others
          - genre overlap: share of genres in common (Jaccard), so a sci-fi war
            epic is not matched with a family drama just because both say "family"
          - a small bonus for good ratings
        Titles that share no genre at all are left out when enough others exist.
        """
        positions = self.titles.index[self.titles["tconst"] == tconst]
        if len(positions) == 0:
            return self.titles.iloc[0:0]
        if self.vectors is None:
            self.build()
        i = positions[0]

        pool = self.titles.copy()
        pool["similarity"] = cosine_similarity(self.vectors[i:i + 1], self.vectors)[0]
        own_genres = genre_set(pool.at[i, "genres"])
        pool["genre_overlap"] = pool["genres"].map(lambda g: jaccard(own_genres, genre_set(g)))
        pool = pool.drop(index=i)

        sharing = pool[pool["genre_overlap"] > 0]
        if len(sharing) >= k:
            pool = sharing

        top_similarity = pool["similarity"].max() or 1
        pool["score"] = (SIMILAR_WEIGHTS["story"] * pool["similarity"] / top_similarity
                         + SIMILAR_WEIGHTS["genre"] * pool["genre_overlap"]
                         + SIMILAR_WEIGHTS["rating"] * pool["averageRating"] / 10)
        return pool.sort_values("score", ascending=False).head(k)


SIMILAR_WEIGHTS = {"story": 0.55, "genre": 0.35, "rating": 0.10}


def genre_set(genres) -> set[str]:
    return {g.strip() for g in str(genres or "").split(",") if g.strip() and g != "nan"}


def jaccard(a: set, b: set) -> float:
    """Shared items divided by all items: 1.0 = same genres, 0.0 = nothing in common."""
    return len(a & b) / len(a | b) if a and b else 0.0


def apply_filters(titles: pd.DataFrame, filters) -> pd.Series:
    """Boolean mask of the titles that pass the chat filters."""
    mask = pd.Series(True, index=titles.index)
    if filters is None:
        return mask
    if filters.kind:
        mask &= titles["kind"] == filters.kind
    if filters.min_year:
        mask &= titles["startYear"] >= filters.min_year
    if filters.max_year:
        mask &= titles["startYear"] <= filters.max_year
    if filters.min_rating:
        mask &= titles["averageRating"] >= filters.min_rating
    for genre in filters.genres:
        mask &= titles["genres"].fillna("").str.contains(genre, regex=False)
    return mask
