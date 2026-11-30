"""Chat logic: reading filters from the user's message.

Owner: Member 4

Rule-based, no external AI service. Examples it understands:
"a funny series after 2015", "sci-fi movie from the 90s", "rated above 8",
"something like Interstellar". The words used as filters are removed and
the rest is sent to the recommender as the search text.
"""

import re
from dataclasses import dataclass, field

# word in the message -> IMDb genre
GENRE_WORDS = {
    "comedy": "Comedy", "comedies": "Comedy", "funny": "Comedy", "komedi": "Comedy",
    "horror": "Horror", "scary": "Horror", "korku": "Horror",
    "thriller": "Thriller", "gerilim": "Thriller",
    "sci-fi": "Sci-Fi", "scifi": "Sci-Fi", "science fiction": "Sci-Fi", "bilim kurgu": "Sci-Fi",
    "romance": "Romance", "romantic": "Romance", "romantik": "Romance",
    "animation": "Animation", "animated": "Animation", "cartoon": "Animation", "animasyon": "Animation",
    "crime": "Crime", "suç": "Crime",
    "drama": "Drama", "dram": "Drama",
    "documentary": "Documentary", "belgesel": "Documentary",
    "fantasy": "Fantasy", "fantastik": "Fantasy",
    "mystery": "Mystery", "gizem": "Mystery",
    "action": "Action", "aksiyon": "Action",
    "adventure": "Adventure", "macera": "Adventure",
    "historical": "History", "history": "History", "tarih": "History",
    "war": "War", "savaş": "War",
    "musical": "Musical", "music": "Music", "müzik": "Music",
    "sport": "Sport", "sports": "Sport", "spor": "Sport",
    "western": "Western",
}
SERIES_WORDS = ["tv series", "tv show", "series", "show", "shows", "dizi", "diziler"]
MOVIE_WORDS = ["movies", "movie", "films", "film", "filmler"]
FILLER_WORDS = {"a", "an", "the", "some", "something", "me", "i", "want", "to", "watch",
                "recommend", "please", "give", "show", "find", "with", "and", "that", "is",
                "bir", "bana", "öner", "istiyorum", "izlemek", "like", "similar"}


@dataclass
class Filters:
    kind: str | None = None              # "movie" or "series"
    min_year: int | None = None
    max_year: int | None = None
    genres: list[str] = field(default_factory=list)
    min_rating: float | None = None

    def describe(self) -> str:
        parts = []
        if self.kind:
            parts.append("series" if self.kind == "series" else "movies")
        parts += [g.lower() for g in self.genres]
        if self.min_year and self.max_year:
            parts.append(f"{self.min_year}–{self.max_year}")
        elif self.min_year:
            parts.append(f"from {self.min_year}")
        elif self.max_year:
            parts.append(f"until {self.max_year}")
        if self.min_rating:
            parts.append(f"rating {self.min_rating}+")
        return ", ".join(parts)


def _cut(text: str, match: re.Match) -> str:
    return text[:match.start()] + " " + text[match.end():]


def _full_year(two_or_four: str) -> int:
    year = int(two_or_four)
    if year < 100:
        year += 1900 if year > 30 else 2000
    return year


def parse_message(text: str) -> tuple[str, Filters]:
    """Split a message into (search text, filters)."""
    filters = Filters()
    rest = " " + text.lower() + " "

    # rating: "above 8", "rated 7.5+", "at least 8", "8+ rating"
    m = re.search(r"(?:above|over|at least|rated|rating|puanı)\s*(\d(?:\.\d)?)\+?"
                  r"|(\d(?:\.\d)?)\+\s*(?:rating|rated|imdb)?", rest)
    if m:
        filters.min_rating = float(m.group(1) or m.group(2))
        rest = _cut(rest, m)

    # decades: "90s", "1990s", "2010s", "from the 80s"
    m = re.search(r"(?:from the |in the )?\b((?:19|20)?\d0)'?s\b", rest)
    if m:
        start = _full_year(m.group(1))
        filters.min_year, filters.max_year = start, start + 9
        rest = _cut(rest, m)

    # year ranges and limits
    m = re.search(r"\bbetween (\d{4}) and (\d{4})\b|\b(\d{4})\s*-\s*(\d{4})\b", rest)
    if m:
        a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        filters.min_year, filters.max_year = sorted([int(a), int(b)])
        rest = _cut(rest, m)
    m = re.search(r"\b(?:after|since|newer than)\s+(\d{4})\b|\b(\d{4})\s*(?:sonrası|ve sonrası)", rest)
    if m:
        filters.min_year = int(m.group(1) or m.group(2))
        rest = _cut(rest, m)
    m = re.search(r"\b(?:before|older than|until)\s+(\d{4})\b|\b(\d{4})\s*(?:öncesi)", rest)
    if m:
        filters.max_year = int(m.group(1) or m.group(2))
        rest = _cut(rest, m)
    m = re.search(r"\b(?:new|recent|latest|yeni)\b", rest)
    if m and not filters.min_year:
        filters.min_year = 2022
        rest = _cut(rest, m)

    # movie or series
    for words, kind in [(SERIES_WORDS, "series"), (MOVIE_WORDS, "movie")]:
        m = re.search(r"\b(" + "|".join(map(re.escape, words)) + r")\b", rest)
        if m:
            filters.kind = filters.kind or kind
            rest = _cut(rest, m)

    # genres (longest phrases first so "science fiction" wins over "fiction")
    for word in sorted(GENRE_WORDS, key=len, reverse=True):
        m = re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", rest)
        if m:
            genre = GENRE_WORDS[word]
            if genre not in filters.genres:
                filters.genres.append(genre)
            rest = _cut(rest, m)

    words = [w for w in re.findall(r"[\w'-]+", rest) if w not in FILLER_WORDS]
    return " ".join(words), filters


class ChatSession:
    """Keeps the messages of one conversation (in memory only)."""

    def __init__(self):
        self.history: list[dict] = []

    def reply(self, text: str, recommender, k: int = 8) -> dict:
        """Answer a user message with {'text', 'results'} and store both in history."""
        self.history.append({"role": "user", "text": text})
        query, filters = parse_message(text)

        # "more" repeats the last search and skips titles already shown
        shown = [t for m in self.history if m["role"] == "bot" for t in m.get("ids", [])]
        if query.strip() in {"more", "another", "başka", "daha"} and len(self.history) > 1:
            previous = next(m for m in reversed(self.history) if m["role"] == "bot")
            query, filters = previous["query"], previous["filters"]
            results = recommender.recommend(query, filters, k=k, exclude=shown)
        else:
            results = recommender.recommend(query, filters, k=k)

        if results.empty:
            answer = "I couldn't find anything for that. Try fewer filters or other words."
        elif query and (results["similarity"] == 0).all():
            extra = f" that fit ({filters.describe()})" if filters.describe() else ""
            answer = (f"Nothing matched \"{query}\" closely, so here are the best rated titles{extra}. "
                      "Try describing it with other words.")
        else:
            extra = f" ({filters.describe()})" if filters.describe() else ""
            subject = f'"{query}"' if query else "your request"
            answer = f"Here are {len(results)} picks for {subject}{extra}. Type \"more\" for others."

        message = {"role": "bot", "text": answer, "query": query, "filters": filters,
                   "ids": list(results["tconst"]) if not results.empty else []}
        self.history.append(message)
        return {"text": answer, "results": results}
