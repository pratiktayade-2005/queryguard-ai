import os
from dotenv import load_dotenv, find_dotenv
import psycopg
from psycopg import sql

load_dotenv(find_dotenv())

READER = os.getenv("READONLY_USER")
PASSWORD = os.getenv("READONLY_PASSWORD")
TABLES = ["customers", "products", "orders", "order_items"]

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    exists = conn.execute(
        "SELECT 1 FROM pg_roles WHERE rolname = %s", (READER,)
    ).fetchone()
    action = "ALTER" if exists else "CREATE"
    conn.execute(
        sql.SQL("{} ROLE {} LOGIN PASSWORD {}").format(
            sql.SQL(action), sql.Identifier(READER), sql.Literal(PASSWORD)
        )
    )

    conn.execute(
        sql.SQL("ALTER ROLE {} SET statement_timeout = '5s'").format(sql.Identifier(READER))
    )
    conn.execute(
        sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(sql.Identifier(READER))
    )

    dbname = conn.execute("SELECT current_database()").fetchone()[0]
    conn.execute(
        sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
            sql.Identifier(dbname), sql.Identifier(READER)
        )
    )
    conn.execute(
        sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(READER))
    )
    conn.execute(
        sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {}").format(sql.Identifier(READER))
    )
    for table in TABLES:
        conn.execute(
            sql.SQL("GRANT SELECT ON {} TO {}").format(
                sql.Identifier(table), sql.Identifier(READER)
            )
        )

print(f"Read-only user '{READER}' is ready.")