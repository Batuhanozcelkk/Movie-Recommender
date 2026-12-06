"""Flask web app – entry point.

Owner: Member 5

Run with:  python app.py   then open http://127.0.0.1:5000

All decisions (what to show, in which order, which titles match) are made
in Python. The HTML templates in templates/ only display the results.
"""

import hashlib
import os
import re
import secrets
import sys
from pathlib import Path

import pandas as pd
from flask import Flask, abort, redirect, render_template, request, send_file, session, url_for

from movies.chatbot import ChatSession
from movies.home_sections import KIND_NAMES, SORTS, browse_rows, genre_counts, genre_page, home_rows
from movies import dns_fallback
from movies.recommender import Recommender
from movies.series_info import SeriesInfo
from movies import images
from movies.tmdb_client import TMDBClient

BASE = Path(__file__).parent
REAL_DATA = BASE / "data" / "processed" / "titles.csv"
SAMPLE_DATA = BASE / "data" / "sample" / "titles_sample.csv"
EMBEDDING_CACHE = BASE / "data" / "processed" / "embeddings.npz"
EPISODES_FILE = BASE / "data" / "processed" / "episodes.csv.gz"
IMAGE_CACHE = BASE / "data" / "cache" / "images"
TRAILERS_FILE = BASE / "data" / "processed" / "trailers.csv"
EXAMPLE_PROMPTS = [
    "a slow, sad sci-fi movie set in space",
    "funny series after 2018",
    "scary movie with a twist",
    "animated adventure for the whole family",
]

try:
    from dotenv import load_dotenv
    load_dotenv(BASE / ".env")
except ImportError:
    pass


def load_titles() -> tuple[pd.DataFrame, bool]:
    """Use the full dataset when it has been built, otherwise the small demo file."""
    is_demo = not REAL_DATA.exists()
    titles = pd.read_csv(SAMPLE_DATA if is_demo else REAL_DATA)
    titles["overview"] = titles["overview"].fillna("")
    return titles, is_demo


def card(row) -> dict:
    """Everything a template needs to draw one title card."""
    hue = int(hashlib.md5(str(row["primaryTitle"]).encode()).hexdigest()[:6], 16) % 360
    return {
        "id": row["tconst"],
        "title": row["primaryTitle"],
        "year": int(row["startYear"]),
        "kind": "Series" if row["kind"] == "series" else "Movie",
        "genres": str(row.get("genres") or "").replace(",", " · "),
        "rating": f"{row['averageRating']:.1f}",
        "votes": f"{int(row['numVotes']):,}",
        "overview": row.get("overview") or "",
        "poster": images.local_url(row.get("poster"), "w500"),
        "color": f"hsl({hue}, 45%, 32%)",
        "color2": f"hsl({(hue + 40) % 360}, 55%, 18%)",
    }


def cards(df: pd.DataFrame) -> list[dict]:
    return [card(row) for _, row in df.iterrows()]


titles, is_demo = load_titles()
tmdb = TMDBClient(os.getenv("TMDB_API_KEY"))
# Python uses DNS over HTTPS for TMDB when the system DNS is blocked (see movies/dns_fallback.py)
dns_fallback.enable_for(images.IMAGE_HOST)
if tmdb.has_key:
    dns_fallback.enable_for("api.themoviedb.org")
series_info = SeriesInfo.from_file(EPISODES_FILE, tmdb)

# tconst -> YouTube id ("" = TMDB has no trailer); made by scripts/fetch_trailers.py
trailers: dict[str, str] = {}
if TRAILERS_FILE.exists():
    trailers = (pd.read_csv(TRAILERS_FILE, keep_default_na=False, dtype=str)
                  .set_index("tconst")["trailer"].to_dict())


def trailer_of(row) -> str | None:
    """Saved trailer id; for a title not looked up yet, ask TMDB once and remember the answer."""
    tconst = row["tconst"]
    if tconst not in trailers and tmdb.has_key:
        try:
            trailers[tconst] = tmdb.trailer_for(tconst, row["kind"]) or ""
        except ConnectionError:
            return None          # TMDB unreachable right now: try again on the next visit
    key = trailers.get(tconst) or ""
    return key if re.fullmatch(r"[A-Za-z0-9_-]{6,20}", key) else None   # only real YouTube ids
recommender = Recommender(titles)
if not is_demo and recommender.method == "embedding" and not EMBEDDING_CACHE.exists():
    print(f"First start with the full dataset: computing embeddings for {len(titles):,} titles.")
    print("This takes 20-40 minutes once; later starts load them in seconds.")
recommender.load_or_build(None if is_demo else EMBEDDING_CACHE)
chats: dict[str, ChatSession] = {}   # in memory only, cleared when the app stops

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(16)


GENRES = genre_counts(titles, min_titles=20 if is_demo else 100)
GENRE_NAMES = {g for g, _ in GENRES}


@app.context_processor
def common():
    return {"is_demo": is_demo, "method": recommender.method,
            "nav_genres": sorted(g for g, _ in GENRES)}


def current_chat() -> ChatSession:
    if "chat_id" not in session:
        session["chat_id"] = secrets.token_hex(8)
    return chats.setdefault(session["chat_id"], ChatSession())


@app.route("/")
def home():
    rows = [(heading, cards(df)) for heading, df in home_rows(titles, tmdb)]
    hero = rows[0][1][0] if rows else None
    return render_template("home.html", rows=rows, hero=hero)


@app.route("/movies")
@app.route("/series")
def browse():
    kind = "movie" if request.path == "/movies" else "series"
    rows = [(heading, cards(df)) for heading, df in browse_rows(titles, kind, tmdb)]
    hero = rows[0][1][0] if rows else None
    return render_template("home.html", rows=rows, hero=hero, page_title=KIND_NAMES[kind])


@app.route("/img/<size>/<name>")
def image(size, name):
    """Posters and episode images through our app, cached on disk (see movies/images.py)."""
    path = images.cached_image(size, name, IMAGE_CACHE)
    if path is None:
        abort(404)
    return send_file(path, max_age=30 * 24 * 3600)


@app.route("/categories")
def categories():
    return render_template("categories.html", genres=GENRES)


@app.route("/categories/<genre>")
def genre(genre):
    if genre not in GENRE_NAMES:
        abort(404)
    kind = request.args.get("kind") if request.args.get("kind") in KIND_NAMES else None
    sort = request.args.get("sort") if request.args.get("sort") in SORTS else "rating"
    page = max(request.args.get("page", 1, type=int), 1)
    found, total = genre_page(titles, genre, kind, sort, page)
    pages = max((total + 59) // 60, 1)
    return render_template("genre.html", genre=genre, items=cards(found), total=total,
                           kind=kind, sort=sort, page=page, pages=pages,
                           kinds=KIND_NAMES, sorts=SORTS)


@app.route("/chat", methods=["GET", "POST"])
def chat():
    chat_session = current_chat()
    message = request.form.get("message") or request.args.get("q")
    if message and message.strip():
        chat_session.reply(message.strip(), recommender)
        return redirect(url_for("chat"))

    messages = []
    results_by_index = {}
    for i, m in enumerate(chat_session.history):
        messages.append({"role": m["role"], "text": m["text"]})
        if m["role"] == "bot" and m.get("ids"):
            found = titles.set_index("tconst").loc[m["ids"]].reset_index()
            results_by_index[i] = cards(found)
    return render_template("chat.html", messages=messages, results=results_by_index,
                           examples=EXAMPLE_PROMPTS)


@app.route("/chat/clear")
def clear_chat():
    chats.pop(session.get("chat_id", ""), None)
    return redirect(url_for("chat"))


@app.route("/title/<tconst>")
def title(tconst):
    match = titles[titles["tconst"] == tconst]
    if match.empty:
        abort(404)
    row = match.iloc[0]
    similar = cards(recommender.similar_to(tconst, k=12))
    info, episodes, season = None, [], None
    if row["kind"] == "series":
        info = series_info.summary(row)
        if info["season_numbers"]:
            requested = request.args.get("season", type=int)
            season = requested if requested in info["season_numbers"] else info["season_numbers"][0]
            episodes = series_info.season(tconst, season)
    return render_template("title.html", t=card(row), similar=similar, trailer=trailer_of(row),
                           info=info, episodes=episodes, season=season)


def port_in_use(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


if __name__ == "__main__":
    # On Windows a second copy can start on the same port without an error,
    # while the old copy keeps answering. Stop early with a clear message instead.
    if port_in_use(5000):
        raise SystemExit("Port 5000 is already in use: another copy of the app is still running.\n"
                         "Close it first (Windows: taskkill /F /IM python.exe), then start again.")
    # --public: for sharing through a tunnel link. Debug mode is turned off there,
    # because its error page has a code console that must never be reachable from outside.
    public = "--public" in sys.argv
    if public:
        print("Public mode: debug is off. Share the tunnel link, not this address.")
    # the auto-reloader would load the model and data twice, so it is turned off
    app.run(debug=not public, use_reloader=False, threaded=True)
