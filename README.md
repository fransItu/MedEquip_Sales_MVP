# MedEquip Sales — Hospital Equipment Sales MVP

A working first version of a hospital equipment sales management system.

## Features
- Equipment catalogue and stock management
- Customer management
- Quotations with multiple products
- Convert quotation to invoice
- Automatic stock deduction
- Payment status tracking
- Sales dashboard
- Low-stock alerts
- SQLite database
- Responsive web UI

## Run locally

1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Create a virtual environment:
   - Windows: `python -m venv .venv` then `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install dependencies:
   `pip install -r requirements.txt`
5. Start:
   `python app.py`
6. Open `http://127.0.0.1:5000`

The database is created automatically on first launch.

## Important production work still needed
Before using this with real hospital customers, add authentication/roles, encrypted secrets, audit logging, backups, proper invoice/quotation PDFs, tax/VAT configuration, payment gateway integration, supplier purchasing, serial/batch tracking where applicable, and security hardening.
