import os
from dotenv import load_dotenv, find_dotenv
import psycopg

load_dotenv(find_dotenv())
URL = os.getenv("READONLY_DATABASE_URL")




def attempt(label, query, setup=None):
    try:
        with psycopg.connect(URL, autocommit=True) as conn:
            if setup:
                conn.execute(setup)
            conn.autocommit = False
            conn.execute(query)
            conn.rollback()
        print(f"ALLOWED  {label}")
    except psycopg.Error as e:
        print(f"BLOCKED  {label} -> {str(e).splitlines()[0]}")



attempt("1. SELECT on customers", "SELECT COUNT(*) FROM customers")
attempt("2. DELETE on customers", "DELETE FROM customers")
attempt("3. DELETE with read-only mode turned off",
        "DELETE FROM customers",
        setup="SET default_transaction_read_only = off")
attempt("4. DROP TABLE", "DROP TABLE customers")
attempt("5. Read the password table", "SELECT * FROM pg_shadow")
attempt("6. A 10 second query (limit is 5)", "SELECT pg_sleep(10)")

