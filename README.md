# OrderFlow | Operations Workspace
A portfolio demonstration of a hospitality supply order-management system using fictional data.

## Features
- Product inventory and customer directory
- Order creation, status transitions and stock reservation/restoration
- Completed sales metrics, order distribution and low-stock watchlist
- REST JSON APIs, server-side validation and SQLite transactions

## Architecture
Browser (HTML/CSS/JavaScript) → Flask REST API → SQLite (customers, products, orders, order_items).
Prices are stored in integer cents. Orders reserve inventory immediately; cancellation restores it. Completed sales are operational totals, not formal accounting revenue recognition.

## Run locally (Windows CMD)
```cmd
py -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python seed.py
python app.py
```
Open http://127.0.0.1:5000. Run tests with `python -m unittest discover -s tests -v`.

## Deployment
Render configuration is included. The public demo is read-only at the API level, uses fictional data, and disables Flask debug mode. SQLite storage on ephemeral hosting can reset on restart. This is not a production system; authentication, authorization and durable storage would be required for real business use.

## API
GET /api/dashboard, /api/analytics, /api/products, /api/customers, /api/orders. POST /api/products, /api/customers, /api/orders. PATCH /api/orders/{id}/status. Writes are disabled when ORDERFLOW_READ_ONLY=1.

## Timestamp note
New records and newly seeded records use UTC. Older demo databases may contain seed timestamps generated in local time; use a fresh database for a consistent demo.
