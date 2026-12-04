import os
from dotenv import load_dotenv, find_dotenv
import psycopg

load_dotenv(find_dotenv())

with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    print(conn.execute("SELECT version()").fetchone()[0])


import os
from dotenv import load_dotenv,find_dotenv
import psycopg

load_dotenv(find_dotenv())

with psycopg.connect(os.getenv("DATABASE_URL")) as conn: 
    print(conn.execute("SELECT version()").fetchnone()[0])