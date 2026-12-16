"""
Extract all 18 MariaDB views from `cch` and generate PostgreSQL 14+ `002_cch_views_postgres.sql`.
Read-only against MariaDB.
"""

from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

import mysql.connector
from dotenv import load_dotenv

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
AI_ENV = PROJECT_ROOT / "CCH-AI-ENGINE" / ".env"
if AI_ENV.exists():
    load_dotenv(AI_ENV, override=False)

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "cch")


def convert_view_sql_to_pg(raw_sql: str) -> str:
    s = raw_sql.strip()
    # Remove schema qualifier `cch`.
    s = re.sub(rf"`{re.escape(DB_NAME)}`\.", "", s, flags=re.IGNORECASE)
    # Remove backticks -> PostgreSQL folds unquoted identifiers to lowercase cleanly
    s = s.replace("`", "")
    # Replace MySQL ifnull( -> coalesce(
    s = re.sub(r"\bifnull\s*\(", "COALESCE(", s, flags=re.IGNORECASE)
    # Replace MySQL curdate() -> CURRENT_DATE
    s = re.sub(r"\bcurdate\s*\(\s*\)", "CURRENT_DATE", s, flags=re.IGNORECASE)
    # Replace MySQL now() / current_timestamp() -> CURRENT_TIMESTAMP
    s = re.sub(r"\bcurrent_timestamp\s*\(\s*\)", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
    s = re.sub(r"\bnow\s*\(\s*\)", "CURRENT_TIMESTAMP", s, flags=re.IGNORECASE)
    # Replace MySQL substr(col,1,10) = substr(CURRENT_TIMESTAMP,1,10) -> col::date = CURRENT_DATE
    s = re.sub(
        r"\bsubstr\s*\(\s*([a-zA-Z0-9_.]+)\s*,\s*1\s*,\s*10\s*\)\s*=\s*substr\s*\(\s*CURRENT_TIMESTAMP\s*,\s*1\s*,\s*10\s*\)",
        r"(\1)::date = CURRENT_DATE",
        s,
        flags=re.IGNORECASE,
    )
    # Replace MySQL utf8mb4 / latin1 introducers like _utf8mb4'abc' or _latin1'abc'
    s = re.sub(r"_[a-zA-Z0-9]+'((?:[^']|'')*)'", r"'\1'", s)
    # Replace MySQL cast(... as char charset utf8mb4) -> cast(... as text)
    s = re.sub(r"cast\(([^)]+?)\s+as\s+char(?:\(\d+\))?(?:\s+charset\s+\w+)?\)", r"CAST(\1 AS TEXT)", s, flags=re.IGNORECASE)
    # Replace `as default` reserved alias if any -> `as "default"`
    s = re.sub(r"\bAS\s+default\b", 'AS "default"', s, flags=re.IGNORECASE)
    # Replace MySQL timestampdiff(DAY, a, b) -> EXTRACT(EPOCH FROM (b - a))/86400
    s = re.sub(
        r"\btimestampdiff\s*\(\s*DAY\s*,\s*([^,]+?)\s*,\s*([^)]+?)\s*\)",
        r"FLOOR(EXTRACT(EPOCH FROM (\2 - \1)) / 86400)::INTEGER",
        s,
        flags=re.IGNORECASE,
    )
    # Replace MySQL to_days(x) - to_days(y) -> ((x)::date - (y)::date)
    s = re.sub(
        r"\bto_days\s*\(([^)]+?)\)\s*-\s*to_days\s*\(([^)]+?)\)",
        r"((\1)::date - (\2)::date)",
        s,
        flags=re.IGNORECASE,
    )
    # Replace datediff(a, b) -> ((a)::date - (b)::date)
    s = re.sub(
        r"\bdatediff\s*\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)",
        r"((\1)::date - (\2)::date)",
        s,
        flags=re.IGNORECASE,
    )
    # Replace MySQL `<>` or `!=` and `and`/`or` fine; fix `find_in_set(a, b) > 0` or `find_in_set(a, b)`
    s = re.sub(
        r"\bfind_in_set\s*\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)\s*>\s*0",
        r"(\1 = ANY(string_to_array(COALESCE(\2, ''), ',')))",
        s,
        flags=re.IGNORECASE,
    )
    return s


def main() -> None:
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )
    cur = conn.cursor()
    cur.execute(
        """
        SELECT TABLE_NAME, VIEW_DEFINITION
        FROM information_schema.VIEWS
        WHERE TABLE_SCHEMA = %s
        ORDER BY TABLE_NAME ASC
        """,
        (DB_NAME,),
    )
    rows: List[Tuple[str, str]] = cur.fetchall()
    cur.close()
    conn.close()

    # Order views so views that don't depend on other views come first
    view_names = {r[0].lower() for r in rows}
    ordered: List[Tuple[str, str]] = []
    remaining = list(rows)
    for _ in range(len(rows) + 2):
        if not remaining:
            break
        progressed = False
        next_rem = []
        created_set = {x[0].lower() for x in ordered}
        for name, defn in remaining:
            low_def = defn.lower()
            deps = {v for v in view_names if v != name.lower() and re.search(rf"\b{re.escape(v)}\b", low_def)}
            if deps.issubset(created_set):
                ordered.append((name, defn))
                progressed = True
            else:
                next_rem.append((name, defn))
        remaining = next_rem
        if not progressed:
            ordered.extend(remaining)
            break

    lines = [
        "-- =============================================================================",
        "-- PT Pos Indonesia (Persero) — CCH v2.0 Enterprise (API v2 PostgreSQL Views)",
        f"-- Auto-generated from MariaDB `{DB_NAME}` ({len(ordered)} views) on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "-- =============================================================================",
        "",
        "BEGIN;",
        "",
    ]

    for name, raw_def in ordered:
        pg_def = convert_view_sql_to_pg(raw_def)
        print(f"=== {name} ===")
        print(pg_def[:260] + ("..." if len(pg_def) > 260 else ""))
        lines.append(f"-- View: {name}")
        lines.append(f"CREATE OR REPLACE VIEW {name.lower()} AS")
        lines.append(f"{pg_def};")
        lines.append("")

    lines.append("COMMIT;")
    lines.append("")

    out_path = SCRIPT_DIR / "002_cch_views_postgres.sql"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWRITTEN {len(ordered)} views to {out_path}")


if __name__ == "__main__":
    main()
