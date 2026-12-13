
from database import get_db_connection, init_db
from contextlib import closing
from datetime import datetime, timedelta, timezone
import random

random.seed(42)
init_db()

customers = [
    ("Meridian Hotels", "orders@meridian.example", ""),
    ("Atlas Hospitality", "sales@atlas.example", ""),
    ("Urban Suites", "admin@urban.example", ""),
    ("Horizon Resorts", "orders@horizon.example", ""),
    ("Vertex Enterprises", "sales@vertex.example", ""),
    ("BluePeak Hotels", "admin@bluepeak.example", ""),
    ("Nova Living", "orders@nova.example", ""),
    ("Crestline Group", "sales@crestline.example", "")
]

products = [
    ("Premium Cotton Towel Set", 4500, 120),
    ("Executive Desk Lamp", 8900, 45),
    ("Hotel Bedding Collection", 12500, 80),
    ("Stainless Steel Kettle", 6500, 60),
    ("Luxury Bathrobe", 7500, 35),
    ("Digital Room Safe", 18900, 8),
    ("Hospitality Welcome Kit", 2500, 150),
    ("Memory Foam Pillow", 5500, 90),
    ("Commercial Coffee Maker", 24500, 6),
    ("Premium Luggage Rack", 9500, 40),
    ("LED Vanity Mirror", 11500, 7),
    ("Housekeeping Supply Kit", 8500, 55)
]

with closing(get_db_connection()) as conn:
    with conn:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        if existing:
            print("Database already contains customer data.")
            print("Seed skipped to prevent duplicates.")
        else:
            conn.executemany("""
                INSERT INTO customers
                (name, email, phone)
                VALUES (?, ?, ?)
            """, customers)

            conn.executemany("""
                INSERT INTO products
                (name, price_cents, stock)
                VALUES (?, ?, ?)
            """, products)

            customer_ids = [
                row["id"] for row in conn.execute(
                    "SELECT id FROM customers"
                )
            ]

            for i in range(24):
                product = conn.execute("""
                    SELECT * FROM products
                    WHERE stock >= 5
                    ORDER BY RANDOM()
                    LIMIT 1
                """).fetchone()

                quantity = random.randint(1, 5)

                status = random.choice([
                    "Pending",
                    "Processing",
                    "Completed",
                    "Completed",
                    "Cancelled"
                ])

                created_at = (
                    datetime.now(timezone.utc) -
                    timedelta(days=random.randint(0, 30))
                ).strftime("%Y-%m-%d %H:%M:%S")

                cursor = conn.execute("""
                    INSERT INTO orders
                    (customer_id, status, created_at)
                    VALUES (?, ?, ?)
                """, (
                    random.choice(customer_ids),
                    status,
                    created_at
                ))

                conn.execute("""
                    INSERT INTO order_items
                    (order_id, product_id, quantity,
                     unit_price_cents)
                    VALUES (?, ?, ?, ?)
                """, (
                    cursor.lastrowid,
                    product["id"],
                    quantity,
                    product["price_cents"]
                ))

                if status != "Cancelled":
                    conn.execute("""
                        UPDATE products
                        SET stock = stock - ?
                        WHERE id = ?
                    """, (quantity, product["id"]))

            print("Demo data added successfully!")
            print("8 customers")
            print("12 products")
            print("24 orders")
