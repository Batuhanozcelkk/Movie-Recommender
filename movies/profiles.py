"""Viewer profiles, kept in a small SQLite database (data/profiles.db).

Owner: Member 5

A profile has only a display name, an avatar and the result of the taste
quiz. There are no passwords, e-mail addresses or other personal data:
the course rules forbid storing real people's personal data.
"""

import json
import sqlite3
import threading
from datetime import datetime

MAX_PROFILES = 8
MAX_NAME = 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    avatar      TEXT NOT NULL,
    created     TEXT NOT NULL,
    taste       TEXT,            -- JSON: what the quiz found out (NULL until the quiz is done)
    genres      TEXT,            -- JSON list of the genres picked in the quiz
    favorites   TEXT,            -- JSON list of the favourite titles picked in the quiz (at least 5)
    viewer_type TEXT
);
CREATE TABLE IF NOT EXISTS watched (
    profile_id  INTEGER NOT NULL,
    tconst      TEXT NOT NULL,
    watched_at  TEXT NOT NULL,
    PRIMARY KEY (profile_id, tconst)
);
"""


class ProfileError(ValueError):
    """A request that cannot be done, with a message for the user."""


class ProfileStore:
    def __init__(self, path):
        # one connection shared by Flask's threads, guarded by a lock
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript(SCHEMA)
            self.db.commit()

    @staticmethod
    def _to_dict(row) -> dict | None:
        if row is None:
            return None
        profile = dict(row)
        for field in ("taste", "genres", "favorites"):
            profile[field] = json.loads(profile[field]) if profile[field] else None
        profile["quiz_done"] = profile["taste"] is not None
        return profile

    def all(self) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT * FROM profiles ORDER BY id").fetchall()
        return [self._to_dict(r) for r in rows]

    def get(self, profile_id) -> dict | None:
        if profile_id is None:
            return None
        with self.lock:
            row = self.db.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        return self._to_dict(row)

    def create(self, name: str, avatar: str) -> int:
        name = " ".join(str(name).split())[:MAX_NAME]
        if not name:
            raise ProfileError("Please enter a name.")
        with self.lock:
            count = self.db.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
            if count >= MAX_PROFILES:
                raise ProfileError(f"You can have at most {MAX_PROFILES} profiles. Delete one first.")
            cursor = self.db.execute(
                "INSERT INTO profiles (name, avatar, created) VALUES (?, ?, ?)",
                (name, avatar, datetime.now().isoformat(timespec="seconds")))
            self.db.commit()
            return cursor.lastrowid

    def delete(self, profile_id) -> None:
        with self.lock:
            self.db.execute("DELETE FROM watched WHERE profile_id = ?", (profile_id,))
            self.db.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
            self.db.commit()

    # ---------- "I watched this" ----------

    def watched(self, profile_id) -> list[str]:
        """Title ids the profile marked as watched, most recent first."""
        with self.lock:
            rows = self.db.execute("SELECT tconst FROM watched WHERE profile_id = ? "
                                   "ORDER BY watched_at DESC, rowid DESC", (profile_id,)).fetchall()
        return [r["tconst"] for r in rows]

    def is_watched(self, profile_id, tconst: str) -> bool:
        with self.lock:
            row = self.db.execute("SELECT 1 FROM watched WHERE profile_id = ? AND tconst = ?",
                                  (profile_id, tconst)).fetchone()
        return row is not None

    def toggle_watched(self, profile_id, tconst: str) -> bool:
        """Mark as watched, or unmark if it already was. Returns the new state."""
        with self.lock:
            removed = self.db.execute("DELETE FROM watched WHERE profile_id = ? AND tconst = ?",
                                      (profile_id, tconst)).rowcount
            if not removed:
                self.db.execute("INSERT INTO watched (profile_id, tconst, watched_at) VALUES (?, ?, ?)",
                                (profile_id, tconst, datetime.now().isoformat(timespec="seconds")))
            self.db.commit()
        return not removed

    def save_quiz_result(self, profile_id, taste: dict, genres: list, favorites: list,
                         viewer_type: str) -> None:
        with self.lock:
            self.db.execute(
                "UPDATE profiles SET taste = ?, genres = ?, favorites = ?, viewer_type = ? WHERE id = ?",
                (json.dumps(taste), json.dumps(genres), json.dumps(favorites), viewer_type, profile_id))
            self.db.commit()
