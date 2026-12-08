"""SQLite access. Every mutation commits immediately (write-through)."""
import sqlite3
from pathlib import Path
from typing import Any, Iterable, List


class Database:
    """Thin SQLite wrapper (WAL, synchronous=FULL, commit per mutation)."""

    def __init__(self, path: Path) -> None:
        """Open the DB and apply schema.sql. O(1)."""
        self.path = Path(path)
        self.conn = sqlite3.connect(str(self.path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=FULL")
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        self.conn.executescript(schema)
        self.conn.commit()

    def query(self, sql: str, params: Iterable[Any] = ()) -> List[sqlite3.Row]:
        """Run a SELECT and return all rows. O(rows)."""
        return self.conn.execute(sql, tuple(params)).fetchall()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        """Run one mutation and commit. Returns lastrowid."""
        cur = self.conn.execute(sql, tuple(params))
        self.conn.commit()
        return cur.lastrowid

    def close(self) -> None:
        """Close the connection. O(1)."""
        self.conn.close()
