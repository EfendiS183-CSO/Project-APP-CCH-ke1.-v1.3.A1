"""
CCH Pos Indonesia v2.0 Enterprise — Safe Data Migrator (MariaDB `cch` -> PostgreSQL `cch_v2`)
=============================================================================================
Fitur Keamanan & Kualitas Data:
  - 100% READ-ONLY pada MariaDB sumber (zero risiko merusak API v1).
  - Mendukung `--dry-run` (uji baca & sanitasi data tanpa menulis ke PostgreSQL).
  - Sanitasi otomatis:
      * Zero-date MySQL ('0000-00-00', '0000-00-00 00:00:00') -> NULL
      * NUL byte ('\\x00') pada TEXT/VARCHAR (ditolak PostgreSQL) -> dihapus aman
      * Tipe `datetime.timedelta` (kolom TIME MySQL) -> dikonversi ke string HH:MM:SS
  - Penyelarasan otomatis `setval(pg_get_serial_sequence(...))` untuk kolom IDENTITY.
  - Verifikasi paritas jumlah baris (MariaDB vs PostgreSQL) di akhir proses.

Contoh Pemakaian:
  # 1. Uji kering (aman tanpa menyentuh PostgreSQL):
  python migrate_mariadb_to_pg.py --dry-run

  # 2. Migrasi skema + seluruh data ke PostgreSQL lokal Laragon:
  python migrate_mariadb_to_pg.py --apply-schema --pg-dsn "postgresql://postgres:postgres@127.0.0.1:5432/cch_v2"

  # 3. Migrasi sebagian tabel inti saja (uji coba cepat):
  python migrate_mariadb_to_pg.py --apply-schema --tables cchfust,cch_sumber_pengaduan,cch_kantor,cchentri
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, List, Sequence

import mysql.connector
from dotenv import load_dotenv

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
AI_ENV = PROJECT_ROOT / "CCH-AI-ENGINE" / ".env"
if AI_ENV.exists():
    load_dotenv(AI_ENV, override=False)

MYSQL_HOST = os.getenv("DB_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("DB_PORT", "3306"))
MYSQL_USER = os.getenv("DB_USER", "root")
MYSQL_PASSWORD = os.getenv("DB_PASSWORD", "")
MYSQL_DB = os.getenv("DB_NAME", "cch")

DEFAULT_PG_DSN = os.getenv(
    "PG_DSN",
    "postgresql://postgres:postgres@127.0.0.1:5432/cch_v2",
)
SCHEMA_SQL_PATH = SCRIPT_DIR / "001_cch_schema_postgres.sql"
AUDIT_JSON_PATH = SCRIPT_DIR / "audit_report.json"

RESERVED_IDENTS = {
    "user", "order", "group", "table", "select", "where", "from",
    "limit", "offset", "default", "check", "primary", "references",
    "desc", "asc", "all", "and", "or", "not", "in", "is", "null",
    "true", "false", "end", "case", "when", "then", "else", "to",
    "for", "grant", "column", "constraint", "window", "current_user",
}


def pg_ident(name: str) -> str:
    low = name.lower()
    if low in RESERVED_IDENTS or not re.match(r"^[a-z_][a-z0-9_]*$", low):
        return f'"{low}"'
    return low


def sanitize_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, str):
        # Clean NUL bytes forbidden by PostgreSQL UTF-8 text columns
        if "\x00" in val:
            val = val.replace("\x00", "")
        if val.startswith("0000-00-00"):
            return None
        return val
    if isinstance(val, (bytes, bytearray)):
        return bytes(val)
    if isinstance(val, datetime.timedelta):
        total_seconds = int(val.total_seconds()) % 86400
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return val


def load_base_tables(mysql_cur) -> List[str]:
    mysql_cur.execute(
        """
        SELECT TABLE_NAME
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_NAME ASC
        """,
        (MYSQL_DB,),
    )
    return [row[0] for row in mysql_cur.fetchall()]


def get_table_columns(mysql_cur, table_name: str) -> List[tuple[str, bool]]:
    mysql_cur.execute(
        """
        SELECT COLUMN_NAME, EXTRA
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION ASC
        """,
        (MYSQL_DB, table_name),
    )
    return [(r[0], "auto_increment" in (r[1] or "").lower()) for r in mysql_cur.fetchall()]


def has_primary_key(mysql_cur, table_name: str) -> bool:
    mysql_cur.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND INDEX_NAME = 'PRIMARY'
        """,
        (MYSQL_DB, table_name),
    )
    return int(mysql_cur.fetchone()[0]) > 0


def migrate_table(
    mysql_conn,
    pg_conn,
    table_name: str,
    batch_size: int,
    dry_run: bool,
    truncate_first: bool,
) -> dict[str, Any]:
    meta_cur = mysql_conn.cursor()
    cols_meta = get_table_columns(meta_cur, table_name)
    col_names = [c[0] for c in cols_meta]
    identity_cols = [c[0] for c in cols_meta if c[1]]
    table_has_pk = has_primary_key(meta_cur, table_name)
    meta_cur.close()

    read_cur = mysql_conn.cursor(buffered=False)
    mysql_cols_sql = ", ".join(f"`{c}`" for c in col_names)
    read_cur.execute(f"SELECT {mysql_cols_sql} FROM `{table_name}`")

    t_pg = pg_ident(table_name)
    pg_cols_sql = ", ".join(pg_ident(c) for c in col_names)
    placeholders = ", ".join(["%s"] * len(col_names))
    conflict_clause = " ON CONFLICT DO NOTHING" if table_has_pk else ""
    insert_sql = f"INSERT INTO {t_pg} ({pg_cols_sql}) VALUES ({placeholders}){conflict_clause}"

    total_read = 0
    sanitized_nulls = 0

    if not dry_run and truncate_first:
        with pg_conn.cursor() as pcur:
            pcur.execute(f"TRUNCATE TABLE {t_pg} RESTART IDENTITY CASCADE")
        pg_conn.commit()

    while True:
        batch = read_cur.fetchmany(batch_size)
        if not batch:
            break
        cleaned_rows: List[Sequence[Any]] = []
        for row in batch:
            cleaned = []
            for v in row:
                sv = sanitize_value(v)
                if v is not None and sv is None:
                    sanitized_nulls += 1
                cleaned.append(sv)
            cleaned_rows.append(tuple(cleaned))
        total_read += len(cleaned_rows)

        if not dry_run:
            with pg_conn.cursor() as pcur:
                pcur.executemany(insert_sql, cleaned_rows)
            pg_conn.commit()

    read_cur.close()

    pg_count = None
    if not dry_run:
        with pg_conn.cursor() as pcur:
            # Sync IDENTITY sequences so subsequent inserts in PostgreSQL never collide
            for id_col in identity_cols:
                id_ident = pg_ident(id_col)
                pcur.execute(
                    f"SELECT setval(pg_get_serial_sequence(%s, %s), COALESCE((SELECT MAX({id_ident}) FROM {t_pg}), 1), true)",
                    (table_name.lower(), id_col.lower()),
                )
            pcur.execute(f"SELECT COUNT(*) FROM {t_pg}")
            pg_count = int(pcur.fetchone()[0])
        pg_conn.commit()

    return {
        "table": table_name,
        "mariadb_rows": total_read,
        "postgres_rows": pg_count,
        "sanitized_zero_dates": sanitized_nulls,
        "parity_ok": True if dry_run else (pg_count == total_read),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate CCH MariaDB data to PostgreSQL (API v2)")
    parser.add_argument("--pg-dsn", default=DEFAULT_PG_DSN, help="PostgreSQL DSN (postgresql://user:pass@host:5432/db)")
    parser.add_argument("--dry-run", action="store_true", help="Read & sanitize MariaDB only without writing to PostgreSQL")
    parser.add_argument("--apply-schema", action="store_true", help="Execute 001_cch_schema_postgres.sql before migrating data")
    parser.add_argument("--truncate", action="store_true", help="TRUNCATE target PostgreSQL tables before inserting")
    parser.add_argument("--tables", default="", help="Comma-separated subset of tables (empty = all base tables)")
    parser.add_argument("--batch-size", type=int, default=500, help="Insert batch size (default: 500)")
    args = parser.parse_args()

    mysql_conn = mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        use_pure=True,
    )
    meta_cur = mysql_conn.cursor()
    all_tables = load_base_tables(meta_cur)
    meta_cur.close()

    if args.tables.strip():
        requested = [t.strip() for t in args.tables.split(",") if t.strip()]
        target_tables = [t for t in all_tables if t in requested]
    else:
        target_tables = all_tables

    pg_conn = None
    if not args.dry_run:
        try:
            import psycopg  # type: ignore
            pg_conn = psycopg.connect(args.pg_dsn)
        except ImportError:
            try:
                import psycopg2  # type: ignore
                pg_conn = psycopg2.connect(args.pg_dsn)
            except ImportError:
                print("ERROR: Driver PostgreSQL Python belum terinstal. Jalankan: pip install psycopg[binary]")
                sys.exit(1)

        if args.apply_schema:
            if not SCHEMA_SQL_PATH.exists():
                print(f"ERROR: File DDL tidak ditemukan: {SCHEMA_SQL_PATH}. Jalankan generate_pg_schema.py terlebih dahulu.")
                sys.exit(1)
            print(f"[SCHEMA] Applying {SCHEMA_SQL_PATH.name} ...")
            sql_text = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
            with pg_conn.cursor() as pcur:
                pcur.execute(sql_text)
            pg_conn.commit()
            print("[SCHEMA] Applied cleanly!")

    mode_label = "DRY-RUN (READ-ONLY)" if args.dry_run else "LIVE MIGRATION"
    print(f"=== CCH MariaDB -> PostgreSQL [{mode_label}] | Tables: {len(target_tables)} ===")

    results = []
    for idx, tbl in enumerate(target_tables, start=1):
        res = migrate_table(
            mysql_conn=mysql_conn,
            pg_conn=pg_conn,
            table_name=tbl,
            batch_size=args.batch_size,
            dry_run=args.dry_run,
            truncate_first=args.truncate,
        )
        results.append(res)
        status = "OK" if res["parity_ok"] else "MISMATCH"
        print(
            f"  [{idx:02d}/{len(target_tables):02d}] {tbl:<36} | MariaDB={res['mariadb_rows']:>7} | "
            f"PG={str(res['postgres_rows']):>7} | zero_fixed={res['sanitized_zero_dates']} | {status}"
        )

    total_rows = sum(r["mariadb_rows"] for r in results)
    total_fixed = sum(r["sanitized_zero_dates"] for r in results)
    mismatches = [r for r in results if not r["parity_ok"]]
    print("===========================================================================")
    print(f"DONE | Total Tables: {len(results)} | Total Rows: {total_rows} | Zero-Dates Fixed: {total_fixed} | Mismatches: {len(mismatches)}")

    summary_path = SCRIPT_DIR / ("dry_run_report.json" if args.dry_run else "migration_result.json")
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Report saved to: {summary_path}")

    mysql_conn.close()
    if pg_conn is not None:
        pg_conn.close()


if __name__ == "__main__":
    main()

