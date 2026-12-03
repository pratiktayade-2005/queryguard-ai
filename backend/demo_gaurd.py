from app.security import validate_and_sanitize_sql, SQLSecurityError

CASES = [
    "SELECT * FROM orders",
    "SELECT * FROM orders LIMIT 5000",
    "SELECT status, COUNT(*) FROM orders GROUP BY status",
    "DELETE FROM orders",
    "SELECT * FROM orders; DROP TABLE customers",
    "SELECT * FROM users",
    "SELECT * FROM pg_catalog.pg_user",
    "SELECT pg_sleep(10)",
    "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d",
    "SELECT * INTO newtable FROM orders",
]

for query in CASES:
    try:
        print("ALLOWED", query, "->", validate_and_sanitize_sql(query))
    except SQLSecurityError as e:
        print("BLOCKED", query, "->", e)