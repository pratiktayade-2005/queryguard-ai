import os
import random
from datetime import date, timedelta
from dotenv import load_dotenv, find_dotenv
from faker import Faker
import psycopg

load_dotenv(find_dotenv())

random.seed(42)
Faker.seed(42)
fake = Faker("en_IN")

CITIES = ["Mumbai", "Pune", "Delhi", "Bengaluru", "Hyderabad",
          "Chennai", "Nagpur", "Nashik", "Ahmedabad", "Kolkata"]

PRODUCTS = [
    ("Wireless Mouse", "Electronics", 799),
    ("Bluetooth Speaker", "Electronics", 2499),
    ("USB-C Charger", "Electronics", 1299),
    ("Noise Cancelling Headphones", "Electronics", 5999),
    ("Smart Watch", "Electronics", 3999),
    ("Laptop Stand", "Electronics", 1499),
    ("Mixer Grinder", "Home", 3499),
    ("Air Fryer", "Home", 5499),
    ("Bed Sheet Set", "Home", 1199),
    ("Study Lamp", "Home", 899),
    ("Water Bottle", "Home", 449),
    ("Cookware Set", "Home", 2799),
    ("Yoga Mat", "Fitness", 699),
    ("Dumbbell Set", "Fitness", 1999),
    ("Resistance Bands", "Fitness", 499),
    ("Running Shoes", "Fitness", 3299),
    ("Python Programming Book", "Books", 599),
    ("SQL Cookbook", "Books", 749),
    ("Atomic Habits", "Books", 399),
    ("System Design Handbook", "Books", 899),
    ("Cotton T-Shirt", "Clothing", 499),
    ("Denim Jeans", "Clothing", 1599),
    ("Hoodie", "Clothing", 1299),
    ("Formal Shirt", "Clothing", 1099),
]


def random_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))


with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    with conn.cursor() as cur:
        cur.execute(
            "TRUNCATE order_items, orders, products, customers "
            "RESTART IDENTITY CASCADE"
        )

        customers = []
        for i in range(1, 151):
            first = fake.first_name()
            last = fake.last_name().replace(" ", "")
            email = f"{first.lower()}.{last.lower()}{i}@example.com"
            customers.append((
                f"{first} {last}", email, random.choice(CITIES),
                random_date(date(2024, 1, 1), date(2025, 6, 30)),
            ))
        cur.executemany(
            "INSERT INTO customers (name, email, city, signup_date) "
            "VALUES (%s, %s, %s, %s)", customers
        )

        cur.executemany(
            "INSERT INTO products (name, category, price) VALUES (%s, %s, %s)",
            PRODUCTS,
        )

        cur.execute("SELECT id, signup_date FROM customers")
        customer_rows = cur.fetchall()
        cur.execute("SELECT id, price FROM products")
        product_rows = cur.fetchall()

        weights = [random.randint(1, 10) for _ in customer_rows]
        end_day = date(2026, 12, 1)

        for _ in range(600):
            cust_id, signup = random.choices(customer_rows, weights=weights)[0]
            order_date = random_date(max(signup, date(2025, 1, 1)), end_day)
            status = random.choices(
                ["delivered", "shipped", "pending", "cancelled"],
                weights=[70, 10, 8, 12],
            )[0]
            cur.execute(
                "INSERT INTO orders (customer_id, order_date, status) "
                "VALUES (%s, %s, %s) RETURNING id",
                (cust_id, order_date, status),
            )
            order_id = cur.fetchone()[0]

            items = []
            for prod_id, price in random.sample(product_rows, random.randint(1, 4)):
                items.append((order_id, prod_id, random.randint(1, 3), price))
            cur.executemany(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                "VALUES (%s, %s, %s, %s)", items
            )


with psycopg.connect(os.getenv("DATABASE_URL")) as conn:
    for table in ["customers", "products", "orders", "order_items"]:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count} rows")

    print("\nTop 5 customers by revenue:")
    rows = conn.execute("""
        SELECT c.name, SUM(oi.quantity * oi.unit_price) AS revenue
        FROM customers c
        JOIN orders o ON o.customer_id = c.id
        JOIN order_items oi ON oi.order_id = o.id
        WHERE o.status <> 'cancelled'
        GROUP BY c.id, c.name
        ORDER BY revenue DESC
        LIMIT 5
    """).fetchall()
    for name, revenue in rows:
        print(f"  {name}: Rs {revenue}")