"""
CCH AI Engine — Dual-Engine Database Adapter (MariaDB/MySQL <-> PostgreSQL 14+)
===============================================================================
Memungkinkan seluruh 6 layanan SQL di `CCH-AI-ENGINE` berpindah mulus antara:
  - DB_DRIVER=mysql    (MariaDB :3306 / db: cch)
  - DB_DRIVER=postgres (PostgreSQL 14.5 :5432 / db: cch_v2 via psycopg v3)

Fitur Kompatibilitas Transparan:
  1. `CaseInsensitiveDict`: row["ID_Pengaduan"] dan row["id_pengaduan"] keduanya
     bekerja identik di MySQL maupun PostgreSQL (tanpa ubah 1 key pun di service!).
  2. Auto-`RETURNING` untuk tabel `IDENTITY` (`cchentricus.id_pelanggan`, dll.)
     sehingga `cursor.lastrowid` tetap terisi akurat di PostgreSQL.
  3. Terjemahan otomatis sintaks ringan MySQL -> PostgreSQL (backticks, `IFNULL`,
     `CURDATE()`, `NOW()`, `FIND_IN_SET`).
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence

from app.core.config import settings

logger = logging.getLogger("cch_ai_engine.db_adapter")

# Map tables with IDENTITY PK so PostgreSQL INSERT populates cursor.lastrowid automatically
_IDENTITY_PK_BY_TABLE: Dict[str, str] = {
    "cchentricus": "id_pelanggan",
    "cch_sumber_pengaduan": "id",
    "cch_chatbot_intake_drafts": "id",
    "cch_chatbot_messages": "id",
    "cch_announcement": "announcement_id",
    "cch_help": "help_id",
    "cch_help_categories": "category_id",
    "cch_settings": "option_id",
}

_RE_INSERT_TABLE = re.compile(r"^\s*INSERT\s+(?:IGNORE\s+)?INTO\s+`?([a-zA-Z0-9_]+)`?", re.IGNORECASE)
_RE_INSERT_IGNORE = re.compile(r"^\s*INSERT\s+IGNORE\s+INTO\b", re.IGNORECASE)
_RE_IFNULL = re.compile(r"\bIFNULL\s*\(", re.IGNORECASE)
_RE_CURDATE = re.compile(r"\bCURDATE\s*\(\s*\)", re.IGNORECASE)
_RE_NOW = re.compile(r"\bNOW\s*\(\s*\)", re.IGNORECASE)
_RE_FIND_IN_SET = re.compile(
    r"\bFIND_IN_SET\s*\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)\s*>\s*0",
    re.IGNORECASE,
)
_RE_TIMESTAMPDIFF = re.compile(
    r"\bTIMESTAMPDIFF\s*\(\s*(SECOND|MINUTE|HOUR|DAY)\s*,\s*([^,]+?)\s*,\s*([^)]+?)\s*\)",
    re.IGNORECASE,
)
_TSDIFF_DIVISORS = {"SECOND": "1", "MINUTE": "60", "HOUR": "3600", "DAY": "86400"}


class CaseInsensitiveDict(dict):
    """dict subclass supporting case-insensitive lookups (row['ID_Pengaduan'] == row['id_pengaduan'])."""

    def __init__(self, data: Optional[Dict[str, Any]] = None):
        super().__init__(data or {})
        self._lower_map: Dict[str, str] = {str(k).lower(): k for k in self.keys()}

    def __getitem__(self, key: str) -> Any:
        if super().__contains__(key):
            return super().__getitem__(key)
        actual = self._lower_map.get(str(key).lower())
        if actual is not None:
            return super().__getitem__(actual)
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def __contains__(self, key: object) -> bool:
        if super().__contains__(key):
            return True
        return isinstance(key, str) and key.lower() in self._lower_map


def translate_sql_for_postgres(sql: str) -> tuple[str, Optional[str]]:
    """
    Translates MySQL-flavored SQL into PostgreSQL-compatible SQL.
    Returns (translated_sql, identity_returning_col_or_none).
    """
    s = sql.replace("`", "")
    s = _RE_FIND_IN_SET.sub(r"(\1 = ANY(string_to_array(COALESCE(\2, ''), ',')))", s)
    s = _RE_TIMESTAMPDIFF.sub(
        lambda m: f"FLOOR(EXTRACT(EPOCH FROM (({m.group(3).strip()}) - ({m.group(2).strip()}))) / {_TSDIFF_DIVISORS[m.group(1).upper()]})::BIGINT",
        s,
    )
    s = _RE_IFNULL.sub("COALESCE(", s)
    s = _RE_CURDATE.sub("CURRENT_DATE", s)
    s = _RE_NOW.sub("CURRENT_TIMESTAMP", s)

    if _RE_INSERT_IGNORE.match(s):
        s = _RE_INSERT_IGNORE.sub("INSERT INTO", s)
        stripped = s.rstrip(" \t\r\n;")
        if "ON CONFLICT" not in stripped.upper():
            s = stripped + " ON CONFLICT DO NOTHING"

    returning_col: Optional[str] = None
    m = _RE_INSERT_TABLE.match(s)
    if m and "RETURNING" not in s.upper():
        tbl = m.group(1).lower()
        pk_col = _IDENTITY_PK_BY_TABLE.get(tbl)
        if pk_col:
            s = s.rstrip(" \t\r\n;") + f" RETURNING {pk_col}"
            returning_col = pk_col

    return s, returning_col


class PostgresCompatCursor:
    """Wraps a psycopg v3 cursor to mirror mysql.connector cursor semantics."""

    def __init__(self, raw_cursor: Any, dictionary: bool = False):
        self._cur = raw_cursor
        self._dictionary = dictionary
        self.lastrowid: Optional[int] = None
        self.rowcount: int = -1

    def _wrap_row(self, row: Any) -> Any:
        if row is None:
            return None
        if self._dictionary:
            if isinstance(row, dict):
                return CaseInsensitiveDict(row)
            cols = [desc.name for desc in (self._cur.description or [])]
            return CaseInsensitiveDict(dict(zip(cols, row)))
        return row

    def execute(self, operation: str, params: Optional[Sequence[Any] | Dict[str, Any]] = None) -> Any:
        pg_sql, returning_col = translate_sql_for_postgres(operation)
        self.lastrowid = None
        res = self._cur.execute(pg_sql, params)
        self.rowcount = self._cur.rowcount
        if returning_col:
            row = self._cur.fetchone()
            if row is not None:
                val = row[returning_col] if isinstance(row, dict) else row[0]
                try:
                    self.lastrowid = int(val)
                except (TypeError, ValueError):
                    self.lastrowid = None
        return res

    def executemany(self, operation: str, seq_of_params: Iterable[Any]) -> Any:
        pg_sql, _ = translate_sql_for_postgres(operation)
        res = self._cur.executemany(pg_sql, seq_of_params)
        self.rowcount = self._cur.rowcount
        return res

    def fetchone(self) -> Any:
        return self._wrap_row(self._cur.fetchone())

    def fetchall(self) -> List[Any]:
        return [self._wrap_row(r) for r in self._cur.fetchall()]

    def fetchmany(self, size: int = 1) -> List[Any]:
        return [self._wrap_row(r) for r in self._cur.fetchmany(size)]

    def close(self) -> None:
        self._cur.close()

    def __enter__(self) -> "PostgresCompatCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class PostgresCompatConnection:
    """Wraps a psycopg v3 connection so `.cursor(dictionary=True)` works identically to mysql.connector."""

    def __init__(self, raw_conn: Any):
        self._conn = raw_conn

    def cursor(self, dictionary: bool = False, buffered: bool = False) -> PostgresCompatCursor:
        # buffered is accepted for mysql.connector API parity
        _ = buffered
        if dictionary:
            from psycopg.rows import dict_row
            return PostgresCompatCursor(self._conn.cursor(row_factory=dict_row), dictionary=True)
        return PostgresCompatCursor(self._conn.cursor(), dictionary=False)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()

    def is_connected(self) -> bool:
        return not self._conn.closed

    def __enter__(self) -> "PostgresCompatConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def get_active_db_driver() -> str:
    driver = (settings.DB_DRIVER or "mysql").strip().lower()
    if driver in ("postgres", "postgresql", "pg"):
        return "postgres"
    return "mysql"


def get_db_connection(driver_override: Optional[str] = None) -> Any:
    """
    Returns a DB connection matching `DB_DRIVER` (`mysql` or `postgres`).
    Supports `conn.cursor(dictionary=True)`, `cursor.lastrowid`, `commit()`, `rollback()`, `close()`.
    """
    driver = (driver_override or get_active_db_driver()).strip().lower()
    if driver in ("postgres", "postgresql", "pg"):
        import psycopg

        conn = psycopg.connect(
            host=settings.PG_HOST,
            port=settings.PG_PORT,
            user=settings.PG_USER,
            password=settings.PG_PASSWORD,
            dbname=settings.PG_DB_NAME,
            connect_timeout=5,
        )
        return PostgresCompatConnection(conn)

    import mysql.connector

    return mysql.connector.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )


def get_db_info() -> Dict[str, Any]:
    driver = get_active_db_driver()
    if driver == "postgres":
        return {
            "driver": "postgres",
            "host": settings.PG_HOST,
            "port": settings.PG_PORT,
            "database": settings.PG_DB_NAME,
        }
    return {
        "driver": "mysql",
        "host": settings.DB_HOST,
        "port": settings.DB_PORT,
        "database": settings.DB_NAME,
    }
