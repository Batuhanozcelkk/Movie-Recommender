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
