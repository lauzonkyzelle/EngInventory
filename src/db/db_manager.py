"""SQLite database access and transaction management."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, List, Optional


class Database:
    """Manage the application's SQLite database connection."""

    def __init__(self, path: Path) -> None:
        """Open the database and initialize its schema."""
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(
            str(self.path),
            timeout=30.0,
        )
        self.conn.row_factory = sqlite3.Row

        self._transaction_depth = 0
        self._savepoint_counter = 0
        self._closed = False

        try:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=FULL")
            self.conn.execute("PRAGMA foreign_keys=ON")

            schema_path = Path(__file__).with_name("schema.sql")
            schema = schema_path.read_text(encoding="utf-8")

            self.conn.executescript(schema)
            self.conn.commit()

        except Exception:
            self.conn.close()
            self._closed = True
            raise

    def query(
        self,
        sql: str,
        params: Iterable[Any] = (),
    ) -> List[sqlite3.Row]:
        """Execute a SELECT statement and return all matching rows."""
        self._ensure_open()

        return self.conn.execute(
            sql,
            tuple(params),
        ).fetchall()

    def execute(
        self,
        sql: str,
        params: Iterable[Any] = (),
    ) -> int:
        """Execute a mutation and commit outside an active transaction.

        Returns the last inserted row ID when available.
        """
        self._ensure_open()

        cursor = self.conn.execute(
            sql,
            tuple(params),
        )

        if self._transaction_depth == 0:
            self.conn.commit()

        return cursor.lastrowid or 0

    def execute_many(
        self,
        sql: str,
        parameters: Iterable[Iterable[Any]],
    ) -> None:
        """Execute multiple mutations as one committed operation."""
        self._ensure_open()

        try:
            self.conn.executemany(sql, parameters)

            if self._transaction_depth == 0:
                self.conn.commit()

        except Exception:
            if self._transaction_depth == 0:
                self.conn.rollback()
            raise

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Group multiple database operations into one transaction.

        Nested transactions use SQLite savepoints. An exception rolls
        back the current transaction or nested savepoint.
        """
        self._ensure_open()

        savepoint = None

        if self._transaction_depth == 0:
            self.conn.execute("BEGIN IMMEDIATE")
        else:
            self._savepoint_counter += 1
            savepoint = (
                f"enginventory_sp_{self._savepoint_counter}"
            )
            self.conn.execute(
                f"SAVEPOINT {savepoint}"
            )

        self._transaction_depth += 1

        try:
            yield

        except BaseException:
            self._transaction_depth -= 1

            if savepoint is None:
                self.conn.rollback()
            else:
                self.conn.execute(
                    f"ROLLBACK TO SAVEPOINT {savepoint}"
                )
                self.conn.execute(
                    f"RELEASE SAVEPOINT {savepoint}"
                )

            raise

        else:
            self._transaction_depth -= 1

            try:
                if savepoint is None:
                    self.conn.commit()
                else:
                    self.conn.execute(
                        f"RELEASE SAVEPOINT {savepoint}"
                    )

            except Exception:
                if savepoint is None:
                    self.conn.rollback()
                else:
                    self.conn.execute(
                        f"ROLLBACK TO SAVEPOINT {savepoint}"
                    )
                    self.conn.execute(
                        f"RELEASE SAVEPOINT {savepoint}"
                    )

                raise

    def _ensure_open(self) -> None:
        """Prevent database operations after the connection is closed."""
        if self._closed:
            raise RuntimeError("The database connection is closed.")

    def close(self) -> None:
        """Roll back unfinished work and close the connection."""
        if self._closed:
            return

        if self.conn.in_transaction:
            self.conn.rollback()

        self._transaction_depth = 0
        self.conn.close()
        self._closed = True

    def __enter__(self) -> "Database":
        """Return the database instance for context-manager use."""
        self._ensure_open()
        return self

    def __exit__(
        self,
        exc_type: Optional[type],
        exc_value: Optional[BaseException],
        traceback: Optional[Any],
    ) -> None:
        """Commit successful work or roll back failed work."""
        try:
            if self.conn.in_transaction:
                if exc_type is None:
                    self.conn.commit()
                else:
                    self.conn.rollback()
        finally:
            self.close()
