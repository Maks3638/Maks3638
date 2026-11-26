import sqlite3
import time


class Storage:
    def __init__(self, path: str = "hunter.db"):
        self.db = sqlite3.connect(path)
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS names (
                name TEXT PRIMARY KEY, telegram TEXT, fragment TEXT,
                score INTEGER, checked_at INTEGER)"""
        )
        self.db.commit()

    def seen(self, name: str) -> bool:
        return self.db.execute("SELECT 1 FROM names WHERE name=?", (name,)).fetchone() is not None

    def save(self, r: dict, score: int):
        self.db.execute(
            "INSERT OR REPLACE INTO names VALUES (?,?,?,?,?)",
            (r["name"], r["telegram"], r["fragment"], score, int(time.time())),
        )
        self.db.commit()

    def top_free(self, limit: int = 20):
        return self.db.execute(
            "SELECT name, score FROM names WHERE telegram='free' ORDER BY score DESC LIMIT ?",
            (limit,),
        ).fetchall()

    def stats(self):
        return dict(self.db.execute("SELECT telegram, COUNT(*) FROM names GROUP BY telegram").fetchall())
