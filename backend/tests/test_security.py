import pytest

from app.security import SQLSecurityError, validate_and_sanitize_sql

GOOD_QUERIES = [
    "SELECT * FROM orders",
    "SELECT * FROM orders;",
    "select * from ORDERS",
    "SELECT * FROM public.orders",
    "SELECT status, COUNT(*) AS n FROM orders GROUP BY status ORDER BY n DESC",
    "SELECT c.name, SUM(oi.quantity * oi.unit_price) AS revenue "
    "FROM customers c JOIN orders o ON o.customer_id = c.id "
    "JOIN order_items oi ON oi.order_id = o.id "
    "WHERE o.status <> 'cancelled' GROUP BY c.name ORDER BY revenue DESC LIMIT 5",
    "WITH t AS (SELECT customer_id, COUNT(*) AS n FROM orders GROUP BY customer_id) "
    "SELECT * FROM t",
    "SELECT * FROM orders WHERE status = 'please DROP me'",
]




BAD_QUERIES = [
    ("delete", "DELETE FROM orders"),
    ("drop_table", "DROP TABLE customers"),
    ("update", "UPDATE orders SET status = 'x'"),
    ("insert", "INSERT INTO orders (customer_id) VALUES (1)"),
    ("truncate", "TRUNCATE orders"),
    ("alter", "ALTER TABLE orders ADD COLUMN x INT"),
    ("create", "CREATE TABLE evil (id INT)"),
    ("grant", "GRANT ALL ON orders TO PUBLIC"),
    ("set_session", "SET default_transaction_read_only = off"),
    ("copy", "COPY orders TO '/tmp/orders.csv'"),
    ("explain_delete", "EXPLAIN ANALYZE DELETE FROM orders"),
    ("stacked", "SELECT * FROM orders; DROP TABLE customers"),
    ("stacked_comment", "SELECT 1; -- harmless\nDROP TABLE customers"),
    ("mixed_case", "DeLeTe FROM orders"),
    ("hidden_table", "SELECT * FROM users"),
    ("hidden_table_join", "SELECT * FROM orders o JOIN users u ON u.id = o.customer_id"),
    ("hidden_in_subquery", "SELECT * FROM (SELECT * FROM secrets) x"),
    ("hidden_scalar_subquery", "SELECT (SELECT password FROM users LIMIT 1)"),
    ("pg_shadow", "SELECT * FROM pg_shadow"),
    ("information_schema", "SELECT * FROM information_schema.tables"),
    ("pg_catalog", "SELECT * FROM pg_catalog.pg_user"),
    ("pg_sleep", "SELECT pg_sleep(10)"),
    ("lo_import", "SELECT lo_import('/etc/passwd')"),
    ("current_setting", "SELECT current_setting('server_version')"),
    ("set_config", "SELECT set_config('default_transaction_read_only', 'off', false)"),
    ("dblink", "SELECT * FROM dblink('host=evil', 'SELECT 1') AS t(x int)"),
    ("cte_delete", "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d"),
    ("select_into", "SELECT * INTO newtable FROM orders"),
    ("for_update", "SELECT * FROM orders FOR UPDATE"),
    ("union", "SELECT * FROM orders UNION SELECT * FROM orders"),
    ("empty", ""),
    ("spaces_only", "   \n  "),
    ("gibberish", "hello world, show me everything"),
]




@pytest.mark.parametrize("query", GOOD_QUERIES)
def test_good_queries_are_allowed(query):
    result = validate_and_sanitize_sql(query)
    assert result.upper().startswith(("SELECT", "WITH"))
    assert "LIMIT" in result.upper()


@pytest.mark.parametrize("query", [q for _, q in BAD_QUERIES], ids=[n for n, _ in BAD_QUERIES])
def test_bad_queries_are_blocked(query):
    with pytest.raises(SQLSecurityError):
        validate_and_sanitize_sql(query)







def test_limit_is_added_when_missing():
    assert validate_and_sanitize_sql("SELECT * FROM orders").endswith("LIMIT 100")


def test_small_limit_is_kept():
    assert validate_and_sanitize_sql("SELECT * FROM orders LIMIT 5").endswith("LIMIT 5")


def test_big_limit_is_reduced():
    assert validate_and_sanitize_sql("SELECT * FROM orders LIMIT 5000").endswith("LIMIT 100")


def test_custom_max_limit():
    assert validate_and_sanitize_sql("SELECT * FROM orders", max_limit=10).endswith("LIMIT 10")


def test_comments_are_removed():
    result = validate_and_sanitize_sql("SELECT * FROM orders /* ; DROP TABLE x */ -- bye")
    assert "DROP" not in result.upper()
    assert "--" not in result


def test_result_passes_the_guard_again():
    first = validate_and_sanitize_sql("SELECT * FROM orders LIMIT 5000")
    assert validate_and_sanitize_sql(first) == first


def test_error_message_explains_the_reason():
    with pytest.raises(SQLSecurityError, match="not allowed"):
        validate_and_sanitize_sql("SELECT * FROM users")