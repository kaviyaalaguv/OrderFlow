
from flask import Flask, render_template, request, jsonify
from database import get_db_connection, init_db
from contextlib import closing
from decimal import Decimal, InvalidOperation
import sqlite3
import os
import re

app = Flask(__name__)

init_db()

@app.context_processor
def demo_context():
    return {"read_only": os.getenv("ORDERFLOW_READ_ONLY") == "1"}

@app.before_request
def protect_demo():
    if request.method not in ("GET", "HEAD", "OPTIONS") and os.getenv("ORDERFLOW_READ_ONLY") == "1":
        return jsonify(error="Public demo is read-only"), 403


# PAGE ROUTES

@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/products")
def products():
    return render_template("products.html")


@app.route("/customers")
def customers():
    return render_template("customers.html")


@app.route("/orders")
def orders():
    return render_template("orders.html")


# DASHBOARD API

@app.route("/api/dashboard")
def dashboard_data():
    with closing(get_db_connection()) as conn:
        customers = conn.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        products = conn.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        orders = conn.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        revenue = conn.execute("""
            SELECT COALESCE(
                SUM(oi.quantity * oi.unit_price_cents), 0
            )
            FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            WHERE o.status = 'Completed'
        """).fetchone()[0]

        low_stock = conn.execute("""
            SELECT COUNT(*) FROM products
            WHERE stock < 10
        """).fetchone()[0]

    return jsonify({
        "customers": customers,
        "products": products,
        "orders": orders,
        "revenue": revenue / 100,
        "low_stock": low_stock
    })


@app.get("/api/analytics")
def analytics():
    with closing(get_db_connection()) as conn:
        trend = conn.execute("""SELECT date(o.created_at) AS day,
            SUM(i.quantity*i.unit_price_cents)/100.0 AS total
            FROM orders o JOIN order_items i ON i.order_id=o.id
            WHERE o.status='Completed' GROUP BY date(o.created_at) ORDER BY day""").fetchall()
        statuses = conn.execute("SELECT status, COUNT(*) AS count FROM orders GROUP BY status").fetchall()
        low = conn.execute("SELECT name, stock FROM products WHERE stock < 10 ORDER BY stock, name").fetchall()
    return jsonify(trend=[dict(r) for r in trend], statuses=[dict(r) for r in statuses], low=[dict(r) for r in low], read_only=os.getenv("ORDERFLOW_READ_ONLY")=="1")


# PRODUCT APIs

@app.route("/api/products", methods=["GET"])
def get_products():
    with closing(get_db_connection()) as conn:
        rows = conn.execute(
            "SELECT * FROM products ORDER BY id DESC"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.route("/api/products", methods=["POST"])
def add_product():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400

    try:
        name = str(data.get("name", "")).strip()
        price = Decimal(str(data["price"]))
        stock = data["stock"]

        if (
            not name
            or not price.is_finite()
            or price < 0
            or price != price.quantize(Decimal("0.01"))
            or type(stock) is not int
            or stock < 0
        ):
            raise ValueError

        price_cents = int(price * 100)

        if price_cents > 100000000000 or stock > 1000000:
            raise ValueError

    except (KeyError, ValueError, InvalidOperation, TypeError):
        return jsonify({
            "error": "Enter valid product details"
        }), 400

    with closing(get_db_connection()) as conn:
        with conn:
            cursor = conn.execute("""
                INSERT INTO products
                (name, price_cents, stock)
                VALUES (?, ?, ?)
            """, (name, price_cents, stock))

            product_id = cursor.lastrowid

    return jsonify({
        "message": "Product added successfully",
        "id": product_id
    }), 201


# CUSTOMER APIs

@app.route("/api/customers", methods=["GET"])
def get_customers():
    with closing(get_db_connection()) as conn:
        rows = conn.execute(
            "SELECT * FROM customers ORDER BY id DESC"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.route("/api/customers", methods=["POST"])
def add_customer():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()

    if not name or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return jsonify({
            "error": "Valid name and email are required"
        }), 400

    if phone and (not re.fullmatch(r"[+0-9 ()-]+", phone) or not 7 <= len(re.sub(r"\D", "", phone)) <= 15):
        return jsonify(error="Enter a valid phone number or leave it blank"), 400

    try:
        with closing(get_db_connection()) as conn:
            with conn:
                cursor = conn.execute("""
                    INSERT INTO customers
                    (name, email, phone)
                    VALUES (?, ?, ?)
                """, (name, email, phone))

                customer_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Email already exists"
        }), 409

    return jsonify({
        "message": "Customer added successfully",
        "id": customer_id
    }), 201


# ORDER APIs

@app.route("/api/orders", methods=["GET"])
def get_orders():
    with closing(get_db_connection()) as conn:
        rows = conn.execute("""
            SELECT
                o.id,
                c.name AS customer,
                o.status,
                o.created_at,
                COALESCE(
                    SUM(oi.quantity * oi.unit_price_cents), 0
                ) / 100.0 AS total
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            LEFT JOIN order_items oi ON o.id = oi.order_id
            GROUP BY o.id
            ORDER BY o.id DESC
        """).fetchall()

    return jsonify([dict(row) for row in rows])


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400

    try:
        customer_id = data["customer_id"]
        product_id = data["product_id"]
        quantity = data["quantity"]

        if any(type(v) is not int or v <= 0 for v in
               (customer_id, product_id, quantity)):
            raise ValueError

    except (KeyError, ValueError, TypeError):
        return jsonify({
            "error": "Invalid order details"
        }), 400

    with closing(get_db_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            customer = conn.execute(
                "SELECT id FROM customers WHERE id = ?",
                (customer_id,)
            ).fetchone()

            product = conn.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()

            if not customer or not product:
                return jsonify({
                    "error": "Customer or product not found"
                }), 404

            if product["stock"] < quantity:
                return jsonify({
                    "error": "Insufficient stock"
                }), 409

            cursor = conn.execute("""
                INSERT INTO orders (customer_id)
                VALUES (?)
            """, (customer_id,))

            order_id = cursor.lastrowid

            conn.execute("""
                INSERT INTO order_items
                (order_id, product_id, quantity,
                 unit_price_cents)
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                product_id,
                quantity,
                product["price_cents"]
            ))

            conn.execute("""
                UPDATE products
                SET stock = stock - ?
                WHERE id = ?
            """, (quantity, product_id))

    return jsonify({
        "message": "Order created successfully",
        "order_id": order_id,
        "total": quantity * product["price_cents"] / 100
    }), 201


# UPDATE ORDER STATUS

@app.route("/api/orders/<int:order_id>/status",
           methods=["PATCH"])
def update_order_status(order_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400
    status = data.get("status")

    transitions = {
        "Pending": ["Processing", "Cancelled"],
        "Processing": ["Completed", "Cancelled"],
        "Completed": [],
        "Cancelled": []
    }

    with closing(get_db_connection()) as conn:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            order = conn.execute(
                "SELECT status FROM orders WHERE id = ?",
                (order_id,)
            ).fetchone()

            if not order:
                return jsonify({
                    "error": "Order not found"
                }), 404

            if status not in transitions[order["status"]]:
                return jsonify({
                    "error": "Invalid status transition"
                }), 400

            if status == "Cancelled":
                items = conn.execute("""
                    SELECT product_id, quantity
                    FROM order_items
                    WHERE order_id = ?
                """, (order_id,)).fetchall()

                for item in items:
                    conn.execute("""
                        UPDATE products
                        SET stock = stock + ?
                        WHERE id = ?
                    """, (
                        item["quantity"],
                        item["product_id"]
                    ))

            conn.execute("""
                UPDATE orders SET status = ?
                WHERE id = ?
            """, (status, order_id))

    return jsonify({
        "message": "Order status updated"
    })


if __name__ == "__main__":
    app.run(debug=False)
