import pytest

from movies import avatars
from movies.profiles import MAX_PROFILES, ProfileError, ProfileStore


def test_create_list_delete():
    store = ProfileStore(":memory:")
    pid = store.create("  Ada   Lovelace ", "robot-1")
    profile = store.get(pid)
    assert profile["name"] == "Ada Lovelace" and profile["avatar"] == "robot-1"
    assert profile["quiz_done"] is False
    store.save_quiz_result(pid, {"genres": {"Drama": 3}}, ["Drama"], ["tt1", "tt2", "tt3"], "heart-follower")
    profile = store.get(pid)
    assert profile["quiz_done"] and profile["favorites"] == ["tt1", "tt2", "tt3"]
    store.delete(pid)
    assert store.get(pid) is None and store.all() == []


def test_name_rules_and_limit():
    store = ProfileStore(":memory:")
    with pytest.raises(ProfileError):
        store.create("   ", "cat-1")
    assert len(store.get(store.create("x" * 50, "cat-1"))["name"]) == 20
    for n in range(MAX_PROFILES - 1):
        store.create(f"P{n}", "cat-1")
    with pytest.raises(ProfileError):
        store.create("One too many", "cat-1")


def test_avatars_are_valid_svg():
    all_ids = [a["id"] for a in avatars.all_avatars()]
    assert len(all_ids) == 36 and len(set(all_ids)) == 36
    for avatar_id in all_ids:
        picture = avatars.svg(avatar_id)
        assert picture.startswith("<svg") and picture.endswith("</svg>") and "{bg}" not in picture
    assert avatars.svg("<script>") is None


def test_watched_toggle_and_order():
    store = ProfileStore(":memory:")
    a, b = store.create("A", "cat-1"), store.create("B", "owl-1")
    assert store.toggle_watched(a, "tt1") is True
    store.toggle_watched(a, "tt2")
    store.toggle_watched(b, "tt9")
    assert store.watched(a) == ["tt2", "tt1"]           # most recent first
    assert store.watched(b) == ["tt9"]                  # each profile has its own list
    assert store.toggle_watched(a, "tt1") is False      # second press removes it
    assert store.watched(a) == ["tt2"] and not store.is_watched(a, "tt1")
    store.delete(a)
    assert store.watched(a) == []
