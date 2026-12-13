
# OrderFlow | Business Operations Platform

[![OrderFlow CI](https://github.com/kaviyaalaguv/OrderFlow/actions/workflows/tests.yml/badge.svg)](https://github.com/kaviyaalaguv/OrderFlow/actions/workflows/tests.yml)

A full-stack business operations application designed to streamline customer management, inventory tracking, order fulfilment and sales analytics within a centralized workspace.

## Live Demonstration

[Launch OrderFlow](https://orderflow-r2i9.onrender.com)

The public demonstration uses fictional business data and operates in read-only mode. Full transactional functionality is available when running the application locally.

> Hosted on Render's free tier. Initial loading may take longer after inactivity.

## Business Problem

Businesses managing customers, inventory and orders across separate systems may experience inconsistent records, stock discrepancies and limited operational visibility.

OrderFlow demonstrates how an integrated application can address these challenges through centralized data management, automated business rules and operational reporting.

## Key Features

- Operations dashboard with business KPIs
- Customer record management
- Product catalogue and inventory tracking
- Order creation and lifecycle management
- Automatic inventory deduction
- Stock restoration upon order cancellation
- Insufficient stock validation
- Completed sales analytics
- Order status distribution
- Search functionality
- REST API endpoints
- Read-only public demonstration

## Application Screenshots

### Operations Dashboard

Monitor completed sales, order distribution, customer records and inventory health.

![Operations Dashboard](screenshots/dashboard.png)

### Product Inventory

Manage product records, unit pricing, stock quantities and availability.

![Product Inventory](screenshots/inventory.png)

### Customer Management

Maintain a centralized directory of customer records.

![Customer Management](screenshots/customers.png)

### Order Management

Create orders, calculate order totals and track fulfilment status.

![Order Management](screenshots/orders.png)

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Template Engine | Jinja2 |
| Database | SQLite |
| API | REST, JSON |
| Testing | Python unittest |
| Version Control | Git, GitHub |
| Deployment | Render, Gunicorn |

## System Architecture

```mermaid
flowchart TD
    A[User Interface] --> B[Flask Application]
    B --> C[Business Logic]
    B --> D[REST API]
    C --> E[SQLite Database]
    D --> E
    E --> F[Operational Analytics]
    F --> A
```

## Order Lifecycle

```mermaid
flowchart TD
    A[Create Order] --> B{Sufficient Stock?}
    B -->|No| C[Reject Order]
    B -->|Yes| D[Deduct Inventory]
    D --> E[Pending]
    E --> F[Processing]
    F --> G[Completed]
    E --> H[Cancelled]
    F --> H
    H --> I[Restore Inventory]
    G --> J[Update Completed Sales]
```

## Business Rules

- Orders cannot exceed available inventory.
- Inventory is deducted when an order is created.
- Cancelled orders restore reserved inventory.
- Completed sales exclude pending and cancelled orders.
- Public demo mode prevents unauthorized data modification.

## Testing and Validation

The application was validated through manual functional testing and automated tests.

| Test Scenario | Result |
|---|---|
| Application page loading | Passed |
| Order lifecycle | Passed |
| Insufficient stock validation | Passed |
| Order cancellation | Passed |
| Input validation | Passed |
| Analytics verification | Passed |
| Read-only protection | Passed |

**Automated test results: 7 out of 7 passed.**

Run the automated test suite:

```bash
python -m unittest discover -s tests -v
```

## Local Installation

Clone the repository:

```bash
git clone https://github.com/kaviyaalaguv/OrderFlow.git
cd OrderFlow
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate the environment on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Initialize demonstration data:

```bash
python seed.py
```

Start the application:

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Future Enhancements

- User authentication and role-based access
- PostgreSQL database integration
- Inventory movement audit logs
- Exportable business reports
- Expanded automated test coverage

## Project Purpose

OrderFlow is a portfolio project demonstrating full-stack application development, relational database integration, business process automation, functional testing and cloud deployment.

All demonstration records are fictional.

## Author

**Kaviya Alagu V**

[GitHub Profile](https://github.com/kaviyaalaguv)
Built as a practical demonstration of integrated business operations and full-stack software development.
