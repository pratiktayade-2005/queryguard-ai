import sys
import time
from datetime import date, datetime
from decimal import Decimal

import psycopg

from app.agent import ask
from app.database import run_safe_query
from app.llm import LLMError

PAUSE_SECONDS = 4

REVENUE = "SUM(oi.quantity * oi.unit_price)"
NOT_CANCELLED = "o.status <> 'cancelled'"

CASES = [
    {
        "question": "How many customers are there?",
        "sql": "SELECT COUNT(*) FROM customers",
        "ordered": False,
    },
    {
        "question": "How many products do we sell?",
        "sql": "SELECT COUNT(*) FROM products",
        "ordered": False,
    },
    {
        "question": "How many orders are there in total?",
        "sql": "SELECT COUNT(*) FROM orders",
        "ordered": False,
    },
    {
        "question": "How many orders are still pending?",
        "sql": "SELECT COUNT(*) FROM orders WHERE status = 'pending'",
        "ordered": False,
    },
    {
        "question": "Show the number of orders for each status. Columns: status, count.",
        "sql": "SELECT status, COUNT(*) FROM orders GROUP BY status",
        "ordered": False,
    },
    {
        "question": "Show the number of customers in each city. Columns: city, count.",
        "sql": "SELECT city, COUNT(*) FROM customers GROUP BY city",
        "ordered": False,
    },
    {
        "question": "Show the number of products in each category. Columns: category, count.",
        "sql": "SELECT category, COUNT(*) FROM products GROUP BY category",
        "ordered": False,
    },
    {
        "question": "What is the most expensive product? Show its name and price.",
        "sql": "SELECT name, price FROM products ORDER BY price DESC LIMIT 1",
        "ordered": True,
    },
    {
        "question": "What is the total revenue? Leave out cancelled orders.",
        "sql": f"SELECT {REVENUE} FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE {NOT_CANCELLED}",
        "ordered": False,
    },
    {
        "question": "What is the total quantity of items sold? Leave out cancelled orders.",
        "sql": f"SELECT SUM(oi.quantity) FROM orders o JOIN order_items oi ON oi.order_id = o.id WHERE {NOT_CANCELLED}",
        "ordered": False,
    },
    {
        "question": "Show the total revenue for each product category, leaving out cancelled orders. Columns: category, revenue.",
        "sql": (
            f"SELECT p.category, {REVENUE} FROM orders o "
            "JOIN order_items oi ON oi.order_id = o.id "
            "JOIN products p ON p.id = oi.product_id "
            f"WHERE {NOT_CANCELLED} GROUP BY p.category"
        ),
        "ordered": False,
    },
    {
        "question": "What is the total revenue from the Electronics category? Leave out cancelled orders.",
        "sql": (
            f"SELECT {REVENUE} FROM orders o "
            "JOIN order_items oi ON oi.order_id = o.id "
            "JOIN products p ON p.id = oi.product_id "
            f"WHERE {NOT_CANCELLED} AND p.category = 'Electronics'"
        ),
        "ordered": False,
    },
    {
        "question": "Top 5 customers by revenue, leaving out cancelled orders. Columns: customer name, revenue.",
        "sql": (
            f"SELECT c.name, {REVENUE} AS revenue FROM customers c "
            "JOIN orders o ON o.customer_id = c.id "
            "JOIN order_items oi ON oi.order_id = o.id "
            f"WHERE {NOT_CANCELLED} GROUP BY c.id, c.name ORDER BY revenue DESC LIMIT 5"
        ),
        "ordered": True,
    },
    {
        "question": "Top 3 products by revenue, leaving out cancelled orders. Columns: product name, revenue.",
        "sql": (
            f"SELECT p.name, {REVENUE} AS revenue FROM orders o "
            "JOIN order_items oi ON oi.order_id = o.id "
            "JOIN products p ON p.id = oi.product_id "
            f"WHERE {NOT_CANCELLED} GROUP BY p.id, p.name ORDER BY revenue DESC LIMIT 3"
        ),
        "ordered": True,
    },
    {
        "question": "Which customer city has the highest total revenue, leaving out cancelled orders? Show the city and its revenue.",
        "sql": (
            f"SELECT c.city, {REVENUE} AS revenue FROM customers c "
            "JOIN orders o ON o.customer_id = c.id "
            "JOIN order_items oi ON oi.order_id = o.id "
            f"WHERE {NOT_CANCELLED} GROUP BY c.city ORDER BY revenue DESC LIMIT 1"
        ),
        "ordered": True,
    },
    {
        "question": "How many orders were placed in 2026, counting every status?",
        "sql": "SELECT COUNT(*) FROM orders WHERE EXTRACT(YEAR FROM order_date) = 2026",
        "ordered": False,
    },
    {
        "question": (
            "Show the monthly revenue for 2026, leaving out cancelled orders. "
            "Columns: month (the first day of the month), revenue. Sort by month."
        ),
        "sql": (
            f"SELECT DATE_TRUNC('month', o.order_date)::date AS month, {REVENUE} AS revenue "
            "FROM orders o JOIN order_items oi ON oi.order_id = o.id "
            f"WHERE {NOT_CANCELLED} AND EXTRACT(YEAR FROM o.order_date) = 2026 "
            "GROUP BY 1 ORDER BY 1"
        ),
        "ordered": True,
    },
    {
        "question": "How many customers have never placed an order?",
        "sql": (
            "SELECT COUNT(*) FROM customers c "
            "WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)"
        ),
        "ordered": False,
    },
    {
        "question": "How many delivered orders were placed by customers from Pune?",
        "sql": (
            "SELECT COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id "
            "WHERE o.status = 'delivered' AND c.city = 'Pune'"
        ),
        "ordered": False,
    },
    {
        "question": "What is the average revenue per order, leaving out cancelled orders?",
        "sql": (
            f"SELECT AVG(order_total) FROM (SELECT {REVENUE} AS order_total FROM orders o "
            "JOIN order_items oi ON oi.order_id = o.id "
            f"WHERE {NOT_CANCELLED} GROUP BY o.id) t"
        ),
        "ordered": False,
    },
]


def normalize_value(value):
    if isinstance(value, (Decimal, float)):
        return round(float(value), 2)
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def normalize_rows(rows, ordered):
    cleaned = [tuple(normalize_value(v) for v in row) for row in rows]
    return cleaned if ordered else sorted(cleaned, key=repr)


def expected_rows(case):
    return normalize_rows(run_safe_query(case["sql"])["rows"], case["ordered"])


def check_only():
    print("Checking the expected SQL of every case (no AI calls)...\n")
    for number, case in enumerate(CASES, start=1):
        rows = expected_rows(case)
        print(f"{number:>2}. {len(rows)} row(s), first: {rows[0] if rows else None}  <- {case['question']}")
    print("\nAll expected queries ran. Now run: python evaluate.py")


def main():
    passed = failed = skipped = needed_retry = total_ms = 0

    for number, case in enumerate(CASES, start=1):
        label = f"{number:>2}. {case['question']}"
        try:
            expected = expected_rows(case)
        except Exception as e:
            print(f"{label}\n    The EXPECTED SQL failed. Fix this case first: {e}")
            raise SystemExit(1)

        started = time.perf_counter()
        try:
            result = ask(case["question"])
        except LLMError as e:
            skipped += 1
            print(f"{label}\n    SKIPPED (AI service problem): {e}")
            time.sleep(PAUSE_SECONDS)
            continue
        except psycopg.OperationalError:
            print("The database is not reachable. Start Docker and try again.")
            raise SystemExit(1)
        total_ms += round((time.perf_counter() - started) * 1000)

        if result["attempts"] > 1:
            needed_retry += 1

        if result["status"] != "ok":
            failed += 1
            reason = result["error"] or result["summary"]
            print(f"{label}\n    FAIL: status {result['status']}: {reason}")
        else:
            got = normalize_rows(result["rows"], case["ordered"])
            if got == expected:
                passed += 1
                print(f"{label}\n    PASS (attempts: {result['attempts']})")
            else:
                failed += 1
                print(f"{label}\n    FAIL: the rows are different")
                print(f"    expected: {expected[:3]}")
                print(f"    got:      {got[:3]}")
                print(f"    SQL the AI wrote: {result['sql']}")
        time.sleep(PAUSE_SECONDS)

    answered = passed + failed
    print("\n" + "=" * 60)
    print(f"Correct:  {passed} of {answered} answered questions")
    if answered:
        print(f"Accuracy: {passed / answered * 100:.0f}%")
        print(f"Average time per question: {total_ms // answered} ms")
    print(f"Questions that needed a retry: {needed_retry}")
    print(f"Skipped (AI service problem): {skipped}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check_only()
    else:
        main()