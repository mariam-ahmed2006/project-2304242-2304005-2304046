# GlowUp Cosmetics — Complete Portfolio Demo

A local cosmetics store portfolio project built using Flask, MySQL, HTML, CSS, and JavaScript.

This project demonstrates common e-commerce and inventory management workflows. It is a portfolio demonstration only, not a production commerce system. No real payments, courier services, email delivery, or live supplier integrations are connected.

## Features

### Customer
- Customer registration, login, and logout.
- Browse products and product variants.
- Search products.
- Add products to cart and update quantities.
- Demo checkout with Cash on Delivery or simulated online payment.
- Optional promo codes.
- Customer account information management.
- Order history.

### Admin
- Admin dashboard and sales statistics.
- Create and update products.
- Manage product status.
- Add product variants and inventory batches.
- Track stock quantities and expiration dates.
- Low-stock alerts.
- Supplier management.
- Create and receive supplier orders.
- Promo-code creation and activation/deactivation.
- Sales, best sellers, top customers, pending supplier orders, and promo usage reports.

### Database
- MySQL relational database.
- 12 database tables.
- Foreign keys and constraints.
- Stock movement validation triggers.
- Transaction-based checkout.
- FEFO inventory deduction (First Expiry, First Out).
- Expired batches excluded from available stock.

## Requirements
- Windows 10/11.
- Python 3.10 or newer.
- MySQL Server.
- Visual Studio Code (recommended).

## Installation on Windows

1. Install Python and MySQL Server.
2. Open the project folder in VS Code.
3. Open a PowerShell terminal in the project folder.
4. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

5. Install dependencies:

```powershell
pip install -r website\requirements.txt
```

6. Copy `.env.example` and rename the copy to `.env`.
7. Configure your local MySQL credentials and secret key in `.env`.

## Database Setup

1. Open MySQL Workbench.
2. Open and execute `database/schema.sql`.
3. Open and execute `database/seed.sql`.

**Important:**
- These SQL files are intended for a new, empty demo database.
- Execute `schema.sql` first, then `seed.sql`.
- Run each file only once during initial setup.
- Do not execute these setup files on an existing database containing data.

The configured database name is `glowup_portfolio_v2`.

## Create an Admin Account

Run:

```powershell
python website\create_admin.py
```

Follow the prompts to create the local administrator account.

## Run the Application

Start Flask:

```powershell
python website\app.py
```

Open your browser and visit:

http://127.0.0.1:5000

## Demo Limitations

- No real payment gateway is connected.
- Online payment is simulated.
- Cash on Delivery is for demonstration only.
- No real orders are sent to suppliers or couriers.
- Supplier order creation currently supports one product variant per order through the dashboard.
- The application is intended for local portfolio demonstration.

## Security and Production Notes

This project is not audited production software. Before any public deployment, additional work is required, including CSRF protection, rate limiting, database migrations, secure secret management, automated tests, backups, HTTPS, and production deployment hardening.