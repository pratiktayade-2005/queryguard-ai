import os
from pathlib import Path
from dotenv import load_dotenv, find_dotenv
import psycopg

load_dotenv(find_dotenv())

sql = (Path(__file__).parent / "sql" / "schema.sql").read_text()

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    conn.execute(sql)

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' ORDER BY table_name"
    ).fetchall()
    print("Tables:", [r[0] for r in rows])