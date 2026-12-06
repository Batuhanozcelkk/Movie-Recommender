import app as webapp


def test_pages_load():
    client = webapp.app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/chat").status_code == 200
    first = webapp.titles.iloc[0]["tconst"]
    assert b"More like this" in client.get(f"/title/{first}").data


def test_chat_round_trip():
    client = webapp.app.test_client()
    client.post("/chat", data={"message": "funny series"})
    page = client.get("/chat").data.decode()
    assert "funny series" in page and "picks" in page


def test_unknown_title_is_404():
    assert webapp.app.test_client().get("/title/nope").status_code == 404


def test_browse_pages():
    client = webapp.app.test_client()
    movies = client.get("/movies").data.decode()
    assert "Most Popular Movies" in movies
    assert "Most Popular Series" in client.get("/series").data.decode()


def test_categories_pages():
    client = webapp.app.test_client()
    assert b"Drama" in client.get("/categories").data
    page = client.get("/categories/Drama?kind=series&sort=newest")
    assert page.status_code == 200 and b"Newest" in page.data
    assert client.get("/categories/NotAGenre").status_code == 404


def test_series_page_has_facts():
    client = webapp.app.test_client()
    series_id = webapp.titles[webapp.titles["kind"] == "series"].iloc[0]["tconst"]
    page = client.get(f"/title/{series_id}")
    assert page.status_code == 200


def test_image_route_404_for_bad_name():
    assert webapp.app.test_client().get("/img/w500/not-an-image.txt").status_code == 404


def test_trailer_shown_when_known(monkeypatch):
    row = webapp.titles.iloc[0]
    monkeypatch.setitem(webapp.trailers, row["tconst"], "abcDEF12345")
    page = webapp.app.test_client().get(f"/title/{row['tconst']}").data.decode()
    assert "youtube-nocookie.com/embed/abcDEF12345" in page


def test_no_trailer_section_without_one(monkeypatch):
    row = webapp.titles.iloc[1]
    monkeypatch.setitem(webapp.trailers, row["tconst"], "")
    page = webapp.app.test_client().get(f"/title/{row['tconst']}").data.decode()
    assert "trailer-frame" not in page


def test_bad_trailer_id_is_ignored(monkeypatch):
    row = webapp.titles.iloc[2]
    monkeypatch.setitem(webapp.trailers, row["tconst"], '"><script>')
    page = webapp.app.test_client().get(f"/title/{row['tconst']}").data.decode()
    assert "trailer-frame" not in page
