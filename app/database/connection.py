import os
import sqlite3
from pathlib import Path
from typing import Any

_SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    amount REAL NOT NULL,
    category TEXT NOT NULL,
    date TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    person TEXT NOT NULL DEFAULT ''
)
"""

_POSTGRES_SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id BIGSERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    amount DOUBLE PRECISION NOT NULL,
    category TEXT NOT NULL,
    date TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    person TEXT NOT NULL DEFAULT ''
)
"""


def _is_postgres(database: str) -> bool:
    return database.startswith(("postgresql://", "postgres://"))


class _PostgresConnection:
    """Small compatibility wrapper for the SQLite-style service layer."""

    is_postgres = True

    def __init__(self, url: str):
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL support requires psycopg. Install it with: pip install psycopg[binary]"
            ) from exc
        self._connection = psycopg.connect(url, row_factory=dict_row)

    def execute(self, query: str, parameters: Any = ()):
        # The service uses SQLite's '?' placeholders; psycopg uses '%s'.
        return self._connection.execute(query.replace("?", "%s"), parameters)

    def __enter__(self):
        self._connection.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self._connection.__exit__(exc_type, exc_value, traceback)

    def commit(self):
        self._connection.commit()

    def close(self):
        self._connection.close()


def _database_value(database_path: str | None = None) -> str:
    """Resolve an explicit path first, then deployment environment settings."""
    if database_path and database_path != "expenses.db":
        return database_path
    return os.getenv("DATABASE_URL") or os.getenv("DATABASE_PATH") or database_path or "expenses.db"


def get_connection(database_path: str | None = None):
    database = _database_value(database_path)
    if _is_postgres(database):
        return _PostgresConnection(database)

    path = database
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(database_path: str | None = None) -> None:
    database = _database_value(database_path)
    with get_connection(database) as connection:
        connection.execute(_POSTGRES_SCHEMA if _is_postgres(database) else _SQLITE_SCHEMA)
        if _is_postgres(database):
            columns = {
                row["column_name"]
                for row in connection.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_name = 'expenses'"
                )
            }
        else:
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(expenses)")}
        if "person" not in columns:
            connection.execute("ALTER TABLE expenses ADD COLUMN person TEXT NOT NULL DEFAULT ''")
        connection.commit()
