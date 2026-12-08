from movies.quiz import QUESTIONS, build_taste, valid_answer, viewer_type
from movies.taste import favorite_candidates, recommend_for
from movies.recommender import Recommender


def answers_for(**chosen):
    """Every question answered (middle / first option), with some answers changed."""
    base = {q["id"]: (3 if q["type"] == "scale" else 0) for q in QUESTIONS}
    base.update(chosen)
    return base


def test_there_are_25_valid_questions():
    assert len(QUESTIONS) == 25 and len({q["id"] for q in QUESTIONS}) == 25
    scale = next(q for q in QUESTIONS if q["type"] == "scale")
    assert valid_answer(scale, "5") and not valid_answer(scale, "6") and not valid_answer(scale, "x")


def test_answers_shape_the_taste():
    taste = build_taste(answers_for(mood=0, kind=1, tone=5, intensity=1), ["Animation"])
    assert taste["prefs"]["kind"] == "series"
    assert taste["genres"]["Comedy"] > taste["genres"].get("Crime", 0) and taste["genres"]["Family"] > 0
    assert "Horror" in taste["avoid"] and "War" in taste["avoid"]
    assert taste["genres"]["Animation"] >= 3


def test_picked_genre_is_never_avoided():
    taste = build_taste(answers_for(intensity=1), ["Horror", "Drama", "Crime"])
    assert "Horror" not in taste["avoid"]


def test_viewer_types():
    dark = build_taste(answers_for(mood=1, tone=1, intensity=5, draw=1), ["Crime", "Thriller", "Drama"])
    assert viewer_type(dark)["id"] == "dark-detective"
    light = build_taste(answers_for(mood=0, tone=5, ending=1, company=2), ["Comedy", "Family", "Romance"])
    assert viewer_type(light)["id"] == "comfort-watcher"


def test_candidates_and_recommendations(titles):
    taste = build_taste(answers_for(kind=2), ["Sci-Fi", "Drama", "Comedy"])
    candidates = favorite_candidates(titles, taste, ["Sci-Fi", "Drama", "Comedy"], per_page=6)
    assert 0 < len(candidates) <= 6
    rec = Recommender(titles, method="tfidf")
    rec.build()
    favorites = list(candidates["tconst"][:3])
    recs = recommend_for({"taste": taste, "favorites": favorites}, titles, rec, k=10)
    assert len(recs) > 0 and not set(favorites) & set(recs["tconst"])
    assert list(recs["score"]) == sorted(recs["score"], reverse=True)


def test_recommendations_respect_kind_and_avoid(titles):
    taste = build_taste(answers_for(kind=0, intensity=1, popularity=2), ["Drama", "Comedy", "Romance"])
    rec = Recommender(titles, method="tfidf")
    rec.build()
    recs = recommend_for({"taste": taste, "favorites": []}, titles, rec, k=30)
    assert (recs["kind"] == "movie").all()
    assert not recs["genres"].str.contains("Horror").any()


def test_every_answer_changes_something():
    """No question may be decoration: each option (or scale end) must have an effect."""
    for q in QUESTIONS:
        sides = [q["low"], q["high"]] if q["type"] == "scale" else q["options"]
        for side in sides:
            assert any(side.get(k) for k in ("genres", "traits", "set", "avoid")) or "set" in side, (q["id"], side.get("label"))


def test_min_rating_preference_filters(titles):
    taste = build_taste(answers_for(quality=0), ["Drama", "Comedy", "Crime", "Sci-Fi", "Thriller"])
    assert taste["prefs"]["min_rating"] == 7.5
    rec = Recommender(titles, method="tfidf")
    rec.build()
    recs = recommend_for({"taste": taste, "favorites": []}, titles, rec, k=30)
    assert (recs["averageRating"] >= 7.5).all()
