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
from flask import Flask, Response, abort, g, redirect, render_template, request, send_file, session, url_for

from movies import avatars
from movies.chatbot import ChatSession
from movies.home_sections import (BROWSE_SORTS, KIND_NAMES, SORTS, browse_rows, genre_counts,
                                  genre_page, home_rows)
from movies.home_sections import browse as browse_titles
from movies import dns_fallback
from movies.profiles import ProfileError, ProfileStore
from movies.quiz import (MIN_FAVORITES, MIN_GENRES, QUESTIONS, SCALE_STEPS, VIEWER_TYPE_BY_ID, build_taste,
                         valid_answer, viewer_type)
from movies.recommender import Recommender
from movies.search import TitleSearch
from movies.series_info import SeriesInfo
from movies import images
from movies.taste import favorite_candidates, recommend_for
from movies.tmdb_client import TMDBClient

BASE = Path(__file__).parent
REAL_DATA = BASE / "data" / "processed" / "titles.csv"
SAMPLE_DATA = BASE / "data" / "sample" / "titles_sample.csv"
EMBEDDING_CACHE = BASE / "data" / "processed" / "embeddings.npz"
EPISODES_FILE = BASE / "data" / "processed" / "episodes.csv.gz"
IMAGE_CACHE = BASE / "data" / "cache" / "images"
TRAILERS_FILE = BASE / "data" / "processed" / "trailers.csv"
PROFILE_DB = BASE / "data" / "profiles.db"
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
        "watched": row["tconst"] in getattr(g, "watched", ()),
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


search_index = TitleSearch(titles)
recommender = Recommender(titles)
if not is_demo and recommender.method == "embedding" and not EMBEDDING_CACHE.exists():
    print(f"First start with the full dataset: computing embeddings for {len(titles):,} titles.")
    print("This takes 20-40 minutes once; later starts load them in seconds.")
recommender.load_or_build(None if is_demo else EMBEDDING_CACHE)
chats: dict[str, ChatSession] = {}   # in memory only, cleared when the app stops
profiles = ProfileStore(PROFILE_DB)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(16)


GENRES = genre_counts(titles, min_titles=20 if is_demo else 100)
GENRE_NAMES = {g for g, _ in GENRES}


QUIZ_GENRES = sorted(g for g, _ in genre_counts(titles, min_titles=1)
                     if g not in ("Adult", "News", "Talk-Show", "Reality-TV", "Game-Show", "Short"))
# pages that work without choosing a profile first
OPEN_ENDPOINTS = {"static", "image", "avatar", "profiles_page", "profile_new", "profile_select",
                  "profile_delete"}
QUIZ_ENDPOINTS = {"quiz_question", "quiz_genres", "quiz_favorites"}


def current_profile() -> dict | None:
    return profiles.get(session.get("profile_id"))


@app.before_request
def require_profile():
    """Like Netflix: choose a profile first; a new profile goes through the quiz first."""
    if request.endpoint is None or request.endpoint in OPEN_ENDPOINTS:
        return None
    profile = current_profile()
    if profile is None:
        session.pop("profile_id", None)
        return redirect(url_for("profiles_page"))
    if not profile["quiz_done"] and request.endpoint not in QUIZ_ENDPOINTS:
        return redirect(url_for("quiz_question", n=1))
    g.profile = profile
    g.watched_list = profiles.watched(profile["id"])
    g.watched = set(g.watched_list)       # cards show a tick for these
    return None


@app.context_processor
def common():
    return {"is_demo": is_demo, "method": recommender.method,
            "nav_genres": sorted(name for name, _ in GENRES), "profile": current_profile(),
            "watched_count": len(getattr(g, "watched", ()))}


def current_chat() -> ChatSession:
    if "chat_id" not in session:
        session["chat_id"] = secrets.token_hex(8)
    return chats.setdefault(session["chat_id"], ChatSession())


@app.route("/")
def home():
    rows = [(heading, cards(df), link) for heading, df, link in home_rows(titles, tmdb)]
    hero = rows[0][1][0] if rows else None
    profile = current_profile()
    for_you = recommend_for(profile, titles, recommender, k=20, watched=g.watched)
    if not for_you.empty:
        rows.insert(0, (f"For {profile['name']}", cards(for_you), url_for("for_you")))
    return render_template("home.html", rows=rows, hero=hero)


@app.route("/movies")
@app.route("/series")
def browse():
    kind = "movie" if request.path == "/movies" else "series"
    rows = [(heading, cards(df), link) for heading, df, link in browse_rows(titles, kind, tmdb)]
    hero = rows[0][1][0] if rows else None
    return render_template("home.html", rows=rows, hero=hero, page_title=KIND_NAMES[kind])


@app.route("/img/<size>/<name>")
def image(size, name):
    """Posters and episode images through our app, cached on disk (see movies/images.py)."""
    path = images.cached_image(size, name, IMAGE_CACHE)
    if path is None:
        abort(404)
    return send_file(path, max_age=30 * 24 * 3600)


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()[:100]
    found = search_index.search(query, limit=60) if query else titles.iloc[0:0]
    return render_template("search.html", query=query, items=cards(found))


@app.route("/browse")
def browse_all():
    args = request.args
    filters = {
        "kind": args.get("kind") if args.get("kind") in KIND_NAMES else None,
        "genre": args.get("genre") if args.get("genre") in GENRE_NAMES else None,
        "year_from": args.get("year_from", type=int),
        "year_to": args.get("year_to", type=int),
        "min_rating": args.get("min_rating", type=float),
        "sort": args.get("sort") if args.get("sort") in BROWSE_SORTS else "popular",
    }
    page = max(args.get("page", 1, type=int), 1)
    found, total = browse_titles(titles, page=page, **filters)
    pages = max((total + 59) // 60, 1)
    link_args = {k: v for k, v in filters.items() if v not in (None, "")}
    return render_template("browse.html", items=cards(found), total=total, page=page, pages=pages,
                           f=filters, link_args=link_args, kinds=KIND_NAMES, sorts=BROWSE_SORTS,
                           genres=sorted(GENRE_NAMES), year_min=int(titles["startYear"].min()),
                           year_max=int(titles["startYear"].max()))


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
                           is_watched=tconst in g.watched,
                           info=info, episodes=episodes, season=season)


def port_in_use(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


# ---------- profiles ----------

@app.route("/avatar/<avatar_id>.svg")
def avatar(avatar_id):
    picture = avatars.svg(avatar_id)
    if picture is None:
        abort(404)
    return Response(picture, mimetype="image/svg+xml", headers={"Cache-Control": "max-age=86400"})


@app.route("/profiles")
def profiles_page():
    return render_template("profiles.html", profiles=profiles.all(), manage=bool(request.args.get("manage")))


@app.route("/profiles/new", methods=["GET", "POST"])
def profile_new():
    error, name, chosen = None, "", avatars.DEFAULT_AVATAR
    if request.method == "POST":
        name = request.form.get("name", "")
        chosen = request.form.get("avatar") if request.form.get("avatar") in avatars.AVATAR_IDS else chosen
        try:
            session["profile_id"] = profiles.create(name, chosen)
            for key in ("quiz", "quiz_genres", "quiz_picks"):
                session.pop(key, None)
            return redirect(url_for("quiz_question", n=1))
        except ProfileError as problem:
            error = str(problem)
    return render_template("profile_new.html", error=error, name=name, chosen=chosen,
                           avatar_list=avatars.all_avatars(), groups=avatars.GROUPS)


@app.route("/profiles/<int:profile_id>/select", methods=["POST"])
def profile_select(profile_id):
    if profiles.get(profile_id) is None:
        abort(404)
    session["profile_id"] = profile_id
    return redirect(url_for("home"))


@app.route("/profiles/<int:profile_id>/delete", methods=["GET", "POST"])
def profile_delete(profile_id):
    profile = profiles.get(profile_id)
    if profile is None:
        abort(404)
    if request.method == "POST":
        profiles.delete(profile_id)
        if session.get("profile_id") == profile_id:
            session.pop("profile_id", None)
        return redirect(url_for("profiles_page"))
    return render_template("profile_delete.html", p=profile)


# ---------- taste quiz ----------

def quiz_answers() -> dict:
    return session.get("quiz", {})


@app.route("/quiz/<int:n>", methods=["GET", "POST"])
def quiz_question(n):
    if not 1 <= n <= len(QUESTIONS):
        abort(404)
    question = QUESTIONS[n - 1]
    if request.method == "POST":
        answer = request.form.get("answer")
        if valid_answer(question, answer):
            session["quiz"] = {**quiz_answers(), question["id"]: int(answer)}
            if n < len(QUESTIONS):
                return redirect(url_for("quiz_question", n=n + 1))
            return redirect(url_for("quiz_genres"))
    return render_template("quiz.html", q=question, n=n, total=len(QUESTIONS),
                           answer=quiz_answers().get(question["id"]), steps=SCALE_STEPS)


def first_missing_question() -> int | None:
    answers = quiz_answers()
    for n, question in enumerate(QUESTIONS, 1):
        if question["id"] not in answers:
            return n
    return None


@app.route("/quiz/genres", methods=["GET", "POST"])
def quiz_genres():
    missing = first_missing_question()
    if missing:
        return redirect(url_for("quiz_question", n=missing))
    error = None
    chosen = session.get("quiz_genres", [])
    if request.method == "POST":
        chosen = [g for g in request.form.getlist("genre") if g in QUIZ_GENRES]
        if len(chosen) >= MIN_GENRES:
            session["quiz_genres"] = chosen
            return redirect(url_for("quiz_favorites"))
        error = f"Please pick at least {MIN_GENRES} genres (you picked {len(chosen)})."
    return render_template("quiz_genres.html", genres=QUIZ_GENRES, chosen=chosen, error=error,
                           total=len(QUESTIONS), minimum=MIN_GENRES)


@app.route("/quiz/favorites", methods=["GET", "POST"])
def quiz_favorites():
    missing = first_missing_question()
    if missing:
        return redirect(url_for("quiz_question", n=missing))
    genres = session.get("quiz_genres")
    if not genres:
        return redirect(url_for("quiz_genres"))
    taste = build_taste(quiz_answers(), genres)
    known = set(titles["tconst"])
    picks = [t for t in session.get("quiz_picks", []) if t in known]   # chosen on earlier pages
    page = max(request.args.get("page", 0, type=int), 0)
    error = None
    if request.method == "POST":
        on_this_page = set(request.form.getlist("shown"))
        ticked = [t for t in request.form.getlist("title") if t in known]
        # what is ticked on this page replaces this page's earlier choices; other pages stay
        picks = [t for t in picks if t not in on_this_page] + [t for t in ticked if t not in picks]
        session["quiz_picks"] = picks
        if request.form.get("action") == "more":
            return redirect(url_for("quiz_favorites", page=page + 1))
        if len(picks) >= MIN_FAVORITES:
            kind = viewer_type(taste)
            profiles.save_quiz_result(session["profile_id"], taste, genres, picks, kind["id"])
            for key in ("quiz", "quiz_genres", "quiz_picks"):
                session.pop(key, None)
            return redirect(url_for("for_you", welcome=1))
        error = f"Please pick at least {MIN_FAVORITES} titles (you have {len(picks)})."
    candidates = favorite_candidates(titles, taste, genres, page=page)
    picked_elsewhere = cards(titles[titles["tconst"].isin(picks) & ~titles["tconst"].isin(candidates["tconst"])])
    return render_template("quiz_favorites.html", items=cards(candidates), page=page, error=error,
                           total=len(QUESTIONS), picks=picks, picked_elsewhere=picked_elsewhere,
                           minimum=MIN_FAVORITES)


@app.route("/title/<tconst>/watched", methods=["POST"])
def toggle_watched(tconst):
    if not (titles["tconst"] == tconst).any():
        abort(404)
    profiles.toggle_watched(g.profile["id"], tconst)
    back = request.form.get("next", "")
    # only go back to a page of this site
    if not back.startswith("/") or back.startswith("//"):
        back = url_for("title", tconst=tconst)
    return redirect(back)


@app.route("/watched")
def watched_page():
    kind = request.args.get("kind") if request.args.get("kind") in KIND_NAMES else None
    order = {t: i for i, t in enumerate(g.watched_list)}
    found = titles[titles["tconst"].isin(order)]
    if kind:
        found = found[found["kind"] == kind]
    found = found.assign(order=found["tconst"].map(order)).sort_values("order")
    return render_template("watched.html", items=cards(found), kind=kind, kinds=KIND_NAMES,
                           total=len(g.watched_list))


@app.route("/for-you")
def for_you():
    profile = current_profile()
    kind = VIEWER_TYPE_BY_ID.get(profile["viewer_type"])
    favorites = titles[titles["tconst"].isin(profile["favorites"] or [])]
    recs = recommend_for(profile, titles, recommender, k=60, watched=g.watched)
    return render_template("for_you.html", kind=kind, items=cards(recs), favorites=cards(favorites),
                           welcome=bool(request.args.get("welcome")))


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
