import sqlite3
from contextlib import contextmanager
from typing import Iterator

from app.core.paths import SQLITE_DB_PATH, ensure_directories


def get_connection() -> sqlite3.Connection:
    ensure_directories()

    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_connection() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()