import pytest

import app as webapp
from movies.profiles import ProfileStore
from movies.quiz import QUESTIONS, build_taste


@pytest.fixture(autouse=True)
def fresh_profiles(monkeypatch):
    """Every test gets its own empty profile database in memory."""
    monkeypatch.setattr(webapp, "profiles", ProfileStore(":memory:"))


def browser(quiz_done=True):
    """A test browser with a profile chosen (and its quiz finished)."""
    c = webapp.app.test_client()
    pid = webapp.profiles.create("Tester", "cat-1")
    if quiz_done:
        taste = build_taste({}, ["Drama", "Comedy", "Sci-Fi"])
        favorites = list(webapp.titles["tconst"][:3])
        webapp.profiles.save_quiz_result(pid, taste, ["Drama", "Comedy", "Sci-Fi"], favorites, "mind-bender")
    with c.session_transaction() as s:
        s["profile_id"] = pid
    return c


def test_pages_load():
    client = browser()
    assert client.get("/").status_code == 200
    assert client.get("/chat").status_code == 200
    first = webapp.titles.iloc[0]["tconst"]
    assert b"More like this" in client.get(f"/title/{first}").data


def test_chat_round_trip():
    client = browser()
    client.post("/chat", data={"message": "funny series"})
    page = client.get("/chat").data.decode()
    assert "funny series" in page and "picks" in page


def test_unknown_title_is_404():
    assert browser().get("/title/nope").status_code == 404


def test_browse_pages():
    client = browser()
    movies = client.get("/movies").data.decode()
    assert "Most Popular Movies" in movies
    assert "Most Popular Series" in client.get("/series").data.decode()


def test_categories_pages():
    client = browser()
    assert b"Drama" in client.get("/categories").data
    page = client.get("/categories/Drama?kind=series&sort=newest")
    assert page.status_code == 200 and b"Newest" in page.data
    assert client.get("/categories/NotAGenre").status_code == 404


def test_series_page_has_facts():
    client = browser()
    series_id = webapp.titles[webapp.titles["kind"] == "series"].iloc[0]["tconst"]
    page = client.get(f"/title/{series_id}")
    assert page.status_code == 200


def test_image_route_404_for_bad_name():
    assert browser().get("/img/w500/not-an-image.txt").status_code == 404


def test_trailer_shown_when_known(monkeypatch):
    row = webapp.titles.iloc[0]
    monkeypatch.setitem(webapp.trailers, row["tconst"], "abcDEF12345")
    page = browser().get(f"/title/{row['tconst']}").data.decode()
    assert "youtube-nocookie.com/embed/abcDEF12345" in page


def test_no_trailer_section_without_one(monkeypatch):
    row = webapp.titles.iloc[1]
    monkeypatch.setitem(webapp.trailers, row["tconst"], "")
    page = browser().get(f"/title/{row['tconst']}").data.decode()
    assert "trailer-frame" not in page


def test_bad_trailer_id_is_ignored(monkeypatch):
    row = webapp.titles.iloc[2]
    monkeypatch.setitem(webapp.trailers, row["tconst"], '"><script>')
    page = browser().get(f"/title/{row['tconst']}").data.decode()
    assert "trailer-frame" not in page


def test_search_page():
    client = browser()
    name = webapp.titles.iloc[0]["primaryTitle"]
    assert name in client.get("/search", query_string={"q": name}).data.decode()
    assert b"Nothing found" in client.get("/search?q=qqqqzzzzxx").data


def test_browse_page_and_see_all_links():
    client = browser()
    home = client.get("/").data.decode()
    assert "See all" in home
    page = client.get("/browse?kind=movie&sort=rating&min_rating=7").data.decode()
    assert "Browse all" in page and "titles" in page
    assert client.get("/browse?kind=bogus&sort=bogus&page=-3").status_code == 200   # bad input ignored


def test_without_profile_goes_to_whos_watching():
    c = webapp.app.test_client()
    response = c.get("/")
    assert response.status_code == 302 and response.headers["Location"].endswith("/profiles")
    assert b"Who's watching?" in c.get("/profiles").data


def test_unfinished_quiz_is_shown_first():
    response = browser(quiz_done=False).get("/movies")
    assert response.headers["Location"].endswith("/quiz/1")


def test_full_profile_and_quiz_flow():
    c = webapp.app.test_client()
    response = c.post("/profiles/new", data={"name": "  Sude  ", "avatar": "fox-2"})
    assert response.headers["Location"].endswith("/quiz/1")
    for n, question in enumerate(QUESTIONS, 1):
        answer = 3 if question["type"] == "scale" else 0
        c.post(f"/quiz/{n}", data={"answer": answer})
    few = ["Drama", "Comedy", "Sci-Fi"]
    assert b"at least 5" in c.post("/quiz/genres", data={"genre": few}).data      # too few genres
    response = c.post("/quiz/genres", data={"genre": few + ["Crime", "Thriller", "Romance"]})
    assert response.headers["Location"].endswith("/quiz/favorites")
    picks = list(webapp.titles["tconst"][:6])
    assert b"at least 5" in c.post("/quiz/favorites", data={"title": picks[:4], "action": "done"}).data
    response = c.post("/quiz/favorites", data={"title": picks, "action": "done"})
    assert "/for-you" in response.headers["Location"]
    result = c.get("/for-you?welcome=1").data.decode()
    assert "Your result" in result and "Picked for Sude" in result
    assert "For Sude" in c.get("/").data.decode()          # the For You row on the home page
    profile = webapp.profiles.all()[0]
    assert profile["name"] == "Sude" and profile["avatar"] == "fox-2" and profile["quiz_done"]


def test_bad_quiz_answers_are_ignored():
    c = browser(quiz_done=False)
    c.post("/quiz/1", data={"answer": "99"})
    c.post("/quiz/1", data={"answer": "abc"})
    with c.session_transaction() as s:
        assert "mood" not in s.get("quiz", {})


def test_delete_profile_needs_confirmation():
    c = browser()
    pid = webapp.profiles.all()[0]["id"]
    assert b"cannot be undone" in c.get(f"/profiles/{pid}/delete").data
    assert webapp.profiles.get(pid) is not None
    c.post(f"/profiles/{pid}/delete")
    assert webapp.profiles.get(pid) is None
    assert c.get("/").headers["Location"].endswith("/profiles")


def test_avatar_svg():
    c = webapp.app.test_client()
    response = c.get("/avatar/owl-1.svg")
    assert response.status_code == 200 and response.mimetype == "image/svg+xml"
    assert c.get("/avatar/nothing-9.svg").status_code == 404


def test_picks_are_kept_across_pages():
    c = browser(quiz_done=False)
    with c.session_transaction() as s:
        s["quiz"] = {q["id"]: (3 if q["type"] == "scale" else 0) for q in QUESTIONS}
        s["quiz_genres"] = ["Drama", "Comedy", "Sci-Fi", "Crime", "Thriller"]
    ids = list(webapp.titles["tconst"])
    # page 0: 3 ticked, then "Show others"
    response = c.post("/quiz/favorites?page=0", data={"shown": ids[:4], "title": ids[:3], "action": "more"})
    assert response.headers["Location"].endswith("page=1")
    # page 1: 2 more ticked and done -> 5 in total, enough
    response = c.post("/quiz/favorites?page=1", data={"shown": ids[10:14], "title": ids[10:12], "action": "done"})
    assert "/for-you" in response.headers["Location"]
    saved = webapp.profiles.all()[0]["favorites"]
    assert set(saved) == set(ids[:3] + ids[10:12])


def test_unticking_on_a_page_removes_it():
    c = browser(quiz_done=False)
    with c.session_transaction() as s:
        s["quiz"] = {q["id"]: (3 if q["type"] == "scale" else 0) for q in QUESTIONS}
        s["quiz_genres"] = ["Drama", "Comedy", "Sci-Fi", "Crime", "Thriller"]
        s["quiz_picks"] = ["t_a", "t_b"]
    ids = list(webapp.titles["tconst"])
    c.post("/quiz/favorites?page=0", data={"shown": ids[:3], "title": ids[:1], "action": "more"})
    with c.session_transaction() as s:
        assert s["quiz_picks"] == [ids[0]]          # unknown ids dropped, only the ticked one kept


def test_mark_watched_and_list():
    c = browser()
    t1, t2 = webapp.titles["tconst"].iloc[5], webapp.titles["tconst"].iloc[6]
    page = c.get(f"/title/{t1}").data.decode()
    assert "I watched this" in page
    c.post(f"/title/{t1}/watched")
    c.post(f"/title/{t2}/watched")
    assert "watch-btn on" in c.get(f"/title/{t1}").data.decode()
    listing = c.get("/watched").data.decode()
    name1, name2 = webapp.titles["primaryTitle"].iloc[5], webapp.titles["primaryTitle"].iloc[6]
    assert name1 in listing and name2 in listing and listing.index(name2) < listing.index(name1)
    c.post(f"/title/{t1}/watched", data={"next": "/watched"})          # remove from the list page
    assert name1 not in c.get("/watched").data.decode()


def test_watched_redirect_stays_on_site():
    c = browser()
    t = webapp.titles["tconst"].iloc[0]
    response = c.post(f"/title/{t}/watched", data={"next": "https://evil.example"})
    assert response.headers["Location"].endswith(f"/title/{t}")
    assert c.post("/title/nope/watched").status_code == 404


def test_watched_titles_leave_for_you():
    c = browser()
    profile = webapp.profiles.all()[0]
    first = webapp.recommend_for(profile, webapp.titles, webapp.recommender, k=1)["tconst"].iloc[0]
    c.post(f"/title/{first}/watched")
    again = webapp.recommend_for(profile, webapp.titles, webapp.recommender, k=60,
                                 watched=webapp.profiles.watched(profile["id"]))
    assert first not in set(again["tconst"])


def test_profile_menu_has_switch_and_watched():
    page = browser().get("/").data.decode()
    assert "Switch profile" in page and "/watched" in page
