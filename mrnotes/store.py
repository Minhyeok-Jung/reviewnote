"""SQLite 저장소. 경로는 Docker 볼륨(/data) 위에 두어 재배포해도 남게 한다."""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS movies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id INTEGER NOT NULL REFERENCES movies(id),
    text TEXT NOT NULL,
    label TEXT NOT NULL,
    positive REAL NOT NULL,
    created_at TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript(SCHEMA)

    def _connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def ping(self) -> bool:
        try:
            with closing(self._connect()) as db:
                db.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False

    def review_texts(self, title: str) -> list[str]:
        return [r["text"] for r in self.reviews(title) or []]

    def add_review(self, title: str, text: str, label: str, positive: float) -> dict:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._connect()) as db, db:
            db.execute("INSERT OR IGNORE INTO movies(title) VALUES (?)", (title,))
            movie_id = db.execute("SELECT id FROM movies WHERE title = ?", (title,)).fetchone()["id"]
            cur = db.execute(
                "INSERT INTO reviews(movie_id, text, label, positive, created_at) VALUES (?, ?, ?, ?, ?)",
                (movie_id, text, label, positive, now))
            return {"id": cur.lastrowid, "title": title, "text": text, "label": label,
                    "positive": positive, "created_at": now}

    def reviews(self, title: str):
        """영화가 없으면 None."""
        with closing(self._connect()) as db:
            movie = db.execute("SELECT id FROM movies WHERE title = ?", (title,)).fetchone()
            if movie is None:
                return None
            rows = db.execute(
                "SELECT id, text, label, positive, created_at FROM reviews WHERE movie_id = ? ORDER BY id",
                (movie["id"],)).fetchall()
            return [dict(r) for r in rows]

    def movies(self) -> list[dict]:
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT m.title, r.label FROM movies m LEFT JOIN reviews r ON r.movie_id = m.id ORDER BY m.title"
            ).fetchall()
        grouped: dict[str, list[str]] = {}
        for r in rows:
            grouped.setdefault(r["title"], [])
            if r["label"]:
                grouped[r["title"]].append(r["label"])
        return [{"title": t, "labels": labels} for t, labels in grouped.items()]
