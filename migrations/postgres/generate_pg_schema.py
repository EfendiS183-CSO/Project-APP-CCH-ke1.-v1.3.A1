"""
CCH Pos Indonesia v2.0 Enterprise — MariaDB -> PostgreSQL DDL Generator & Forensic Auditor
==========================================================================================
Read-only terhadap MariaDB `cch` (100% aman, tidak mengubah 1 baris pun di MariaDB).
Menghasilkan:
  1. `001_cch_schema_postgres.sql`  — Skema DDL PostgreSQL 14+ untuk seluruh tabel inti CCH
  2. `audit_report.json`            — Laporan forensik lengkap (tabel, view, tipe, anomali, row count)

Jalankan:
  python generate_pg_schema.py
"""

from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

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


def pg_ident(name: str) -> str:
    """
    Quote PostgreSQL identifier cleanly if it contains uppercase or reserved words.
    Strategy: Preserve exact column/table names via lowercase unquoted?
    NO — wait: in Go & Python SQL queries, unquoted `ID_Pengaduan` in PostgreSQL is folded
    automatically to `id_pengaduan`! So creating ALL tables & columns in lowercase unquoted
    identifiers allows existing Go queries (`SELECT ID_Pengaduan FROM cchentri`) to work
    WITHOUT having to double-quote every single column in 44 Go repository files!
    """
    low = name.lower()
    reserved = {
        "user", "order", "group", "table", "select", "where", "from",
        "limit", "offset", "default", "check", "primary", "references",
        "desc", "asc", "all", "and", "or", "not", "in", "is", "null",
        "true", "false", "end", "case", "when", "then", "else", "to",
        "for", "grant", "column", "constraint", "window", "current_user",
    }
    if low in reserved or not re.match(r"^[a-z_][a-z0-9_]*$", low):
        return f'"{low}"'
    return low


def map_mysql_type_to_pg(
    data_type: str,
    column_type: str,
    char_max_len: int | None,
    num_precision: int | None,
    num_scale: int | None,
    is_auto_inc: bool,
) -> Tuple[str, str | None]:
    """
    Convert a MySQL/MariaDB column type to clean PostgreSQL 14+ type + optional CHECK constraint.
    Returns (pg_type, check_expr_or_none).
    """
    dt = (data_type or "").lower()
    ct = (column_type or "").lower()
    is_unsigned = "unsigned" in ct

    if dt == "bigint":
        return ("BIGINT", None)
    if dt == "int":
        return ("BIGINT" if is_unsigned else "INTEGER", None)
    if dt == "mediumint":
        return ("INTEGER", None)
    if dt == "smallint":
        return ("INTEGER" if is_unsigned else "SMALLINT", None)
    if dt == "tinyint":
        if ct.startswith("tinyint(1)"):
            return ("SMALLINT", None)  # Keep numeric 0/1 compatibility with legacy SQL ('0'/'1'/0/1)
        return ("SMALLINT", None)
    if dt in ("decimal", "numeric"):
        if num_precision is not None and num_scale is not None:
            return (f"NUMERIC({num_precision},{num_scale})", None)
        return ("NUMERIC", None)
    if dt == "float":
        return ("REAL", None)
    if dt == "double":
        return ("DOUBLE PRECISION", None)
    if dt in ("varchar", "char"):
        length = char_max_len or 255
        if dt == "char":
            return (f"VARCHAR({length})", None)  # VARCHAR avoids trailing-space padding mismatches
        return (f"VARCHAR({length})", None)
    if dt in ("text", "tinytext", "mediumtext", "longtext"):
        return ("TEXT", None)
    if dt in ("blob", "tinyblob", "mediumblob", "longblob", "binary", "varbinary"):
        return ("BYTEA", None)
    if dt == "json":
        return ("JSONB", None)
    if dt == "date":
        return ("DATE", None)
    if dt == "time":
        return ("TIME", None)
    if dt in ("datetime", "timestamp"):
        return ("TIMESTAMP WITHOUT TIME ZONE", None)
    if dt == "year":
        return ("SMALLINT", None)
    if dt == "enum":
        # Parse enum('A','B','C') -> VARCHAR(max_len) + CHECK (col IN (...))
        vals = re.findall(r"'((?:[^']|'')*)'", column_type or "")
        if vals:
            max_len = max(max(len(v) for v in vals), 16)
            quoted = ", ".join(f"'{v}'" for v in vals)
            return (f"VARCHAR({max_len})", f"IN ({quoted})")
        return ("VARCHAR(64)", None)
    if dt == "set":
        return ("TEXT", None)
    return ("TEXT", None)


def map_default_to_pg(
    default_val: Any,
    pg_type: str,
    is_auto_inc: bool,
    nullable: bool,
) -> str | None:
    if is_auto_inc or default_val is None:
        return None
    raw = str(default_val).strip()
    upper = raw.upper()

    # Handle MySQL zero-dates -> NULL (PostgreSQL strictly forbids 0000-00-00!)
    if raw.startswith("0000-00-00"):
        return None
    if upper in ("CURRENT_TIMESTAMP", "CURRENT_TIMESTAMP()", "NOW()"):
        return "CURRENT_TIMESTAMP"
    if upper == "NULL":
        return "NULL" if nullable else None

    # Strip wrapping quotes if MariaDB returned quoted string default
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        inner = raw[1:-1]
        if inner.startswith("0000-00-00"):
            return None
        if pg_type.startswith(("INTEGER", "BIGINT", "SMALLINT", "NUMERIC", "REAL", "DOUBLE")):
            if inner == "":
                return "0"
            return inner
        return f"'{inner}'"

    if pg_type.startswith(("INTEGER", "BIGINT", "SMALLINT", "NUMERIC", "REAL", "DOUBLE")):
        if re.match(r"^-?\d+(\.\d+)?$", raw):
            return raw
        return None

    escaped = raw.replace("'", "''")
    return f"'{escaped}'"


def main() -> None:
    conn = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )
    cur = conn.cursor(dictionary=True)

    # 1. List all tables & views
    cur.execute(
        """
        SELECT TABLE_NAME, TABLE_TYPE, ENGINE, TABLE_COLLATION
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = %s
        ORDER BY TABLE_TYPE ASC, TABLE_NAME ASC
        """,
        (DB_NAME,),
    )
    all_objects = cur.fetchall()
    base_tables = [o["TABLE_NAME"] for o in all_objects if o["TABLE_TYPE"] == "BASE TABLE"]
    views = [o["TABLE_NAME"] for o in all_objects if o["TABLE_TYPE"] != "BASE TABLE"]

    # 2. Fetch all columns
    cur.execute(
        """
        SELECT TABLE_NAME, COLUMN_NAME, ORDINAL_POSITION, COLUMN_DEFAULT,
               IS_NULLABLE, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH,
               NUMERIC_PRECISION, NUMERIC_SCALE, COLUMN_TYPE, EXTRA
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s
        ORDER BY TABLE_NAME, ORDINAL_POSITION
        """,
        (DB_NAME,),
    )
    cols_by_table: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    data_type_counter: Counter = Counter()
    for row in cur.fetchall():
        cols_by_table[row["TABLE_NAME"]].append(row)
        if row["TABLE_NAME"] in base_tables:
            data_type_counter[row["DATA_TYPE"].lower()] += 1

    # 3. Fetch all indexes & primary keys
    cur.execute(
        """
        SELECT TABLE_NAME, NON_UNIQUE, INDEX_NAME, SEQ_IN_INDEX, COLUMN_NAME
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = %s
        ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX
        """,
        (DB_NAME,),
    )
    indexes_by_table: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    for row in cur.fetchall():
        tbl = row["TABLE_NAME"]
        idx_name = row["INDEX_NAME"]
        if idx_name not in indexes_by_table[tbl]:
            indexes_by_table[tbl][idx_name] = {
                "non_unique": bool(row["NON_UNIQUE"]),
                "columns": [],
            }
        indexes_by_table[tbl][idx_name]["columns"].append(row["COLUMN_NAME"])

    # 4. Fetch foreign keys, triggers, routines
    cur.execute(
        """
        SELECT CONSTRAINT_NAME, TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
        FROM information_schema.KEY_COLUMN_USAGE
        WHERE TABLE_SCHEMA = %s AND REFERENCED_TABLE_NAME IS NOT NULL
        ORDER BY TABLE_NAME, CONSTRAINT_NAME, ORDINAL_POSITION
        """,
        (DB_NAME,),
    )
    foreign_keys = cur.fetchall()

    cur.execute(
        "SELECT TRIGGER_NAME, EVENT_OBJECT_TABLE FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA = %s",
        (DB_NAME,),
    )
    triggers = cur.fetchall()

    cur.execute(
        "SELECT ROUTINE_NAME, ROUTINE_TYPE FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = %s",
        (DB_NAME,),
    )
    routines = cur.fetchall()

    # 5. Audit row counts, zero-dates, auto_increment, enums, views
    row_counts: Dict[str, int] = {}
    zero_date_anomalies: List[Dict[str, Any]] = []
    zero_default_cols: List[str] = []
    auto_inc_cols: List[str] = []
    enum_cols: List[str] = []
    tables_without_pk: List[str] = []

    for tbl in base_tables:
        cur.execute(f"SELECT COUNT(*) AS cnt FROM `{tbl}`")
        row_counts[tbl] = int(cur.fetchone()["cnt"])

        if "PRIMARY" not in indexes_by_table.get(tbl, {}):
            tables_without_pk.append(tbl)

        for col in cols_by_table[tbl]:
            cname = col["COLUMN_NAME"]
            extra = (col["EXTRA"] or "").lower()
            ctype = (col["COLUMN_TYPE"] or "").lower()
            cdef = col["COLUMN_DEFAULT"]
            dt = (col["DATA_TYPE"] or "").lower()

            if "auto_increment" in extra:
                auto_inc_cols.append(f"{tbl}.{cname} ({ctype})")
            if cdef and "0000-00-00" in str(cdef):
                zero_default_cols.append(f"{tbl}.{cname} (default={cdef})")
            if dt in ("enum", "set"):
                enum_cols.append(f"{tbl}.{cname}: {ctype}")

            if dt in ("date", "datetime", "timestamp") and row_counts[tbl] > 0:
                try:
                    cur.execute(
                        f"SELECT COUNT(*) AS zcnt FROM `{tbl}` WHERE CAST(`{cname}` AS CHAR) LIKE %s",
                        ("0000%",),
                    )
                    zcnt = int(cur.fetchone()["zcnt"])
                    if zcnt > 0:
                        zero_date_anomalies.append({"table": tbl, "column": cname, "zero_rows": zcnt})
                except Exception:
                    pass

    # Fetch view definitions for documentation
    view_defs: Dict[str, str] = {}
    for v in views:
        try:
            cur.execute(f"SHOW CREATE VIEW `{v}`")
            vres = cur.fetchone()
            view_defs[v] = vres.get("Create View", "") if vres else ""
        except Exception:
            view_defs[v] = ""

    # 6. Generate PostgreSQL 14+ DDL (`001_cch_schema_postgres.sql`)
    ddl_lines: List[str] = [
        "-- =============================================================================",
        "-- PT Pos Indonesia (Persero) — CCH v2.0 Enterprise (API v2 PostgreSQL Schema)",
        f"-- Auto-generated from MariaDB `{DB_NAME}` on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"-- Base Tables: {len(base_tables)} | Legacy Views (reference): {len(views)}",
        "-- Target: PostgreSQL 14.5+ (Laragon / Production)",
        "--",
        "-- DESIGN STRATEGY (Zero-Rewrite Go/Python Compatibility):",
        "--   * All identifiers are lowercase unquoted, matching PostgreSQL's automatic",
        "--     case-folding so existing SQL queries (`SELECT ID_Pengaduan FROM cchentri`)",
        "--     resolve directly without quoting every column.",
        "--   * Zero-dates ('0000-00-00') are normalized to NULL-safe TIMESTAMP/DATE.",
        "--   * AUTO_INCREMENT columns use standard `GENERATED BY DEFAULT AS IDENTITY`.",
        "-- =============================================================================",
        "",
        "BEGIN;",
        "",
    ]

    for tbl in base_tables:
        t_ident = pg_ident(tbl)
        ddl_lines.append(f"-- Table: {tbl} (MariaDB rows: {row_counts[tbl]})")
        ddl_lines.append(f"CREATE TABLE IF NOT EXISTS {t_ident} (")

        col_defs: List[str] = []
        table_checks: List[str] = []
        pk_cols = indexes_by_table.get(tbl, {}).get("PRIMARY", {}).get("columns", [])

        for col in cols_by_table[tbl]:
            cname = col["COLUMN_NAME"]
            c_ident = pg_ident(cname)
            is_auto_inc = "auto_increment" in (col["EXTRA"] or "").lower()
            nullable = (col["IS_NULLABLE"] or "YES").upper() == "YES"
            cdef = col["COLUMN_DEFAULT"]
            has_zero_default = bool(cdef and "0000-00-00" in str(cdef))
            has_zero_data = any(
                a["table"] == tbl and a["column"] == cname for a in zero_date_anomalies
            )
            # If column had zero-dates in MariaDB, allow NULL in Postgres so data migrates cleanly
            if has_zero_default or has_zero_data:
                nullable = True

            pg_type, check_expr = map_mysql_type_to_pg(
                col["DATA_TYPE"],
                col["COLUMN_TYPE"],
                col["CHARACTER_MAXIMUM_LENGTH"],
                col["NUMERIC_PRECISION"],
                col["NUMERIC_SCALE"],
                is_auto_inc,
            )

            parts = [f"    {c_ident} {pg_type}"]
            if is_auto_inc:
                parts.append("GENERATED BY DEFAULT AS IDENTITY")
            else:
                pg_def = map_default_to_pg(cdef, pg_type, is_auto_inc, nullable)
                if pg_def is not None:
                    parts.append(f"DEFAULT {pg_def}")

            if not nullable or cname in pk_cols:
                parts.append("NOT NULL")

            col_defs.append(" ".join(parts))
            if check_expr:
                table_checks.append(f"    CHECK ({c_ident} {check_expr})")

        if pk_cols:
            pk_list = ", ".join(pg_ident(c) for c in pk_cols)
            col_defs.append(f"    PRIMARY KEY ({pk_list})")

        col_defs.extend(table_checks)
        ddl_lines.append(",\n".join(col_defs))
        ddl_lines.append(");")

        # Secondary indexes
        for idx_name, idx_meta in indexes_by_table.get(tbl, {}).items():
            if idx_name == "PRIMARY":
                continue
            unique_kw = "UNIQUE " if not idx_meta["non_unique"] else ""
            safe_idx_name = re.sub(r"[^a-z0-9_]", "_", f"idx_{tbl}_{idx_name}".lower())[:60]
            cols_sql = ", ".join(pg_ident(c) for c in idx_meta["columns"])
            ddl_lines.append(f"CREATE {unique_kw}INDEX IF NOT EXISTS {safe_idx_name} ON {t_ident} ({cols_sql});")

        ddl_lines.append("")

    if views:
        ddl_lines.append("-- =============================================================================")
        ddl_lines.append(f"-- LEGACY VIEWS DETECTED IN MARIADB ({len(views)} views)")
        ddl_lines.append("-- Note: Review & adapt MySQL-specific functions before enabling views in PG:")
        for v in views:
            ddl_lines.append(f"--   * {v}")
        ddl_lines.append("-- =============================================================================")
        ddl_lines.append("")

    ddl_lines.append("COMMIT;")
    ddl_lines.append("")

    ddl_path = SCRIPT_DIR / "001_cch_schema_postgres.sql"
    ddl_path.write_text("\n".join(ddl_lines), encoding="utf-8")

    # 7. Save JSON forensic audit report
    sorted_counts = sorted(row_counts.items(), key=lambda kv: kv[1], reverse=True)
    report = {
        "generated_at": datetime.now().isoformat(),
        "source_database": DB_NAME,
        "summary": {
            "total_objects": len(all_objects),
            "base_tables": len(base_tables),
            "views": len(views),
            "total_rows": sum(row_counts.values()),
            "foreign_keys_count": len(foreign_keys),
            "triggers_count": len(triggers),
            "routines_count": len(routines),
            "auto_increment_columns_count": len(auto_inc_cols),
            "enum_set_columns_count": len(enum_cols),
            "zero_date_default_columns_count": len(zero_default_cols),
            "zero_date_data_anomalies_count": len(zero_date_anomalies),
            "tables_without_primary_key_count": len(tables_without_pk),
        },
        "data_types": dict(data_type_counter.most_common()),
        "views": views,
        "auto_increment_columns": auto_inc_cols,
        "enum_set_columns": enum_cols,
        "zero_date_default_columns": zero_default_cols,
        "zero_date_data_anomalies": zero_date_anomalies,
        "tables_without_primary_key": tables_without_pk,
        "triggers": triggers,
        "routines": routines,
        "top_tables_by_rows": [{"table": k, "rows": v} for k, v in sorted_counts[:25]],
        "all_base_tables": base_tables,
    }
    report_path = SCRIPT_DIR / "audit_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== AUDIT COMPLETE ===")
    print(json.dumps(report["summary"], indent=2))
    print("VIEWS:", views)
    print("AUTO_INC:", auto_inc_cols)
    print("ENUMS:", enum_cols)
    print("ZERO_DEFAULTS:", zero_default_cols)
    print("ZERO_DATA_ANOMALIES:", zero_date_anomalies)
    print("TABLES_WITHOUT_PK:", tables_without_pk)
    print("TOP_15_TABLES:", sorted_counts[:15])
    print("DDL WRITTEN:", ddl_path, f"({ddl_path.stat().st_size} bytes)")
    print("REPORT WRITTEN:", report_path)

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()

