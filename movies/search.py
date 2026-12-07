"""Search titles by name, tolerant of small typos.

Owner: Member 4

How it works
1. Every title is "normalised": lower case, accents removed (é -> e,
   ş -> s), punctuation dropped. "Shōgun" and "shogun" become the same.
2. An index maps every word to the titles that contain it.
3. Each word of the query is looked up in the index. A word that does not
   exist is corrected to the closest real words (difflib), so
   "brekaing" finds "breaking". The last word may be unfinished
   ("interst" -> "interstellar").
4. Titles containing every query word are scored by how close the whole
   title is to the query, with a small bonus for well-known titles.
"""

import bisect
import difflib
import math
import re
import unicodedata

import pandas as pd

MAX_PREFIX_WORDS = 50
ARTICLES = re.compile(r"^(the|a|an) ")


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text).lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("ı", "i").replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


class TitleSearch:
    def __init__(self, titles: pd.DataFrame):
        self.titles = titles.reset_index(drop=True)
        self.names = [normalise(t) for t in self.titles["primaryTitle"]]
        self.cores = [ARTICLES.sub("", n) for n in self.names]   # "the office" -> "office"
        self.index: dict[str, set[int]] = {}
        for i, name in enumerate(self.names):
            for word in name.split():
                self.index.setdefault(word, set()).add(i)
        self.vocabulary = sorted(self.index)
        votes = self.titles["numVotes"].to_numpy()
        self.fame = [math.log10(max(v, 10)) / 7 for v in votes]   # about 0.1 ... 1.0

    def _prefix_words(self, prefix: str) -> list[str]:
        start = bisect.bisect_left(self.vocabulary, prefix)
        words = []
        for word in self.vocabulary[start:start + MAX_PREFIX_WORDS]:
            if not word.startswith(prefix):
                break
            words.append(word)
        return words

    def _matching_words(self, word: str, is_last: bool) -> list[str]:
        if word in self.index:
            words = [word]
        else:
            words = difflib.get_close_matches(word, self.vocabulary, n=3, cutoff=0.75)
        if is_last and len(word) >= 2:
            words += self._prefix_words(word)
        return words

    def search(self, query: str, limit: int = 60) -> pd.DataFrame:
        """Best matching titles, best first. Empty if nothing fits."""
        q = normalise(query)
        q_core = ARTICLES.sub("", q)
        if not q:
            return self.titles.iloc[0:0]
        words = q.split()
        candidates = None
        for n, word in enumerate(words):
            ids = set()
            for match in self._matching_words(word, n == len(words) - 1):
                ids |= self.index[match]
            candidates = ids if candidates is None else candidates & ids
            if not candidates:
                return self.titles.iloc[0:0]

        scored = []
        for i in candidates:
            name, core = self.names[i], self.cores[i]
            closeness = difflib.SequenceMatcher(None, q_core, core).ratio()
            bonus = 0.5 if core == q_core else 0.2 if core.startswith(q_core) else 0
            scored.append((closeness + bonus + 0.6 * self.fame[i], i))
        scored.sort(reverse=True)
        best = [i for _, i in scored[:limit]]
        return self.titles.iloc[best]
