import os
from dotenv import load_dotenv, find_dotenv
import psycopg

load_dotenv(find_dotenv())


def get_readonly_connection():
    return psycopg.connect(
        os.getenv("READONLY_DATABASE_URL"),
        connect_timeout=3,
    )