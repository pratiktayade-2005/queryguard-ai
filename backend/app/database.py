import os
import time
from dotenv import load_dotenv, find_dotenv
import psycopg

from app.security import validate_and_sanitize_sql

load_dotenv(find_dotenv())


def get_readonly_connection():
    return psycopg.connect(
        os.getenv("READONLY_DATABASE_URL"),
        connect_timeout=3,
    )


def run_safe_query(raw_sql: str) -> dict:
    clean_sql = validate_and_sanitize_sql(raw_sql)

    started = time.perf_counter()
    with get_readonly_connection() as conn:
        cursor = conn.execute(clean_sql)
        columns = [col.name for col in cursor.description]
        rows = cursor.fetchall()
    latency_ms = round((time.perf_counter() - started) * 1000)

    return {
        "sql": clean_sql,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "latency_ms": latency_ms,
    }