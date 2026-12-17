from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).parent
DB = BASE / "hospital_sales.db"
app = Flask(__name__)
app.secret_key = "change-this-secret-key"

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        brand TEXT,
        model TEXT,
        sku TEXT UNIQUE,
        price REAL NOT NULL DEFAULT 0,
        stock INTEGER NOT NULL DEFAULT 0,
        warranty TEXT,
        supplier TEXT,
        description TEXT
    );
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        customer_type TEXT NOT NULL,
        contact_person TEXT,
        phone TEXT,
        email TEXT,
        address TEXT
    );
    CREATE TABLE IF NOT EXISTS quotations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'Draft',
        created_at TEXT NOT NULL,
        notes TEXT,
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    );
    CREATE TABLE IF NOT EXISTS quotation_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        FOREIGN KEY(quotation_id) REFERENCES quotations(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quotation_id INTEGER,
        customer_id INTEGER NOT NULL,
        invoice_number TEXT NOT NULL UNIQUE,
        status TEXT NOT NULL DEFAULT 'Unpaid',
        total REAL NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    );
    CREATE TABLE IF NOT EXISTS sale_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sale_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        FOREIGN KEY(sale_id) REFERENCES sales(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)

    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        conn.executemany("""INSERT INTO products
            (name,category,brand,model,sku,price,stock,warranty,supplier,description)
            VALUES (?,?,?,?,?,?,?,?,?,?)""", [
            ("Patient Monitor", "Patient Monitoring", "MedTech", "PM-800", "PM-800", 28500, 12, "2 years", "MedSupply SA", "Multi-parameter bedside monitor."),
            ("Electric Hospital Bed", "Hospital Furniture", "CarePro", "HB-500", "HB-500", 32500, 8, "3 years", "CarePro SA", "Five-function electric hospital bed."),
            ("12-Lead ECG Machine", "Cardiology", "CardioPlus", "ECG-12", "ECG-12", 18900, 15, "2 years", "CardioPlus SA", "Digital 12-lead ECG with thermal printer."),
            ("Ultrasound System", "Imaging", "SonoTech", "US-500", "US-500", 165000, 3, "3 years", "SonoTech SA", "Portable diagnostic ultrasound system."),
            ("Wheelchair", "Mobility", "MobilityCare", "WC-200", "WC-200", 4200, 30, "1 year", "MobilityCare SA", "Foldable attendant wheelchair.")
        ])
    if conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0:
        conn.executemany("""INSERT INTO customers
            (name,customer_type,contact_person,phone,email,address)
            VALUES (?,?,?,?,?,?)""", [
            ("Pretoria General Clinic", "Clinic", "Dr. M. Naidoo", "012 555 0100", "procurement@example.co.za", "Pretoria, Gauteng"),
            ("Sunrise Private Hospital", "Hospital", "Procurement Office", "011 555 0200", "buying@example.co.za", "Johannesburg, Gauteng")
        ])
    conn.commit()
    conn.close()

@app.context_processor
def inject():
    return {"currency": "R"}

@app.route("/")
def dashboard():
    conn = db()
    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    customers = conn.execute("SELECT * FROM customers ORDER BY id DESC").fetchall()
    sales = conn.execute("""SELECT s.*, c.name customer_name FROM sales s
                            JOIN customers c ON c.id=s.customer_id
                            ORDER BY s.id DESC LIMIT 8""").fetchall()
    total_sales = conn.execute("SELECT COALESCE(SUM(total),0) FROM sales").fetchone()[0]
    unpaid = conn.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE status='Unpaid'").fetchone()[0]
    low_stock = conn.execute("SELECT COUNT(*) FROM products WHERE stock <= 5").fetchone()[0]
    conn.close()
    return render_template("dashboard.html", products=products, customers=customers,
                           sales=sales, total_sales=total_sales, unpaid=unpaid, low_stock=low_stock)

@app.route("/products")
def products():
    conn = db()
    rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    conn.close()
    return render_template("products.html", products=rows)

@app.route("/products/new", methods=["GET","POST"])
def new_product():
    if request.method == "POST":
        conn = db()
        try:
            conn.execute("""INSERT INTO products
                (name,category,brand,model,sku,price,stock,warranty,supplier,description)
                VALUES (?,?,?,?,?,?,?,?,?,?)""", (
                request.form["name"], request.form["category"], request.form.get("brand"),
                request.form.get("model"), request.form.get("sku") or None,
                float(request.form.get("price") or 0), int(request.form.get("stock") or 0),
                request.form.get("warranty"), request.form.get("supplier"), request.form.get("description")))
            conn.commit()
            flash("Product added successfully.", "success")
        except sqlite3.IntegrityError:
            flash("SKU must be unique.", "danger")
        finally:
            conn.close()
        return redirect(url_for("products"))
    return render_template("product_form.html")

@app.route("/customers")
def customers():
    conn = db()
    rows = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    conn.close()
    return render_template("customers.html", customers=rows)

@app.route("/customers/new", methods=["GET","POST"])
def new_customer():
    if request.method == "POST":
        conn = db()
        conn.execute("""INSERT INTO customers
            (name,customer_type,contact_person,phone,email,address)
            VALUES (?,?,?,?,?,?)""", (
            request.form["name"], request.form["customer_type"], request.form.get("contact_person"),
            request.form.get("phone"), request.form.get("email"), request.form.get("address")))
        conn.commit(); conn.close()
        flash("Customer added successfully.", "success")
        return redirect(url_for("customers"))
    return render_template("customer_form.html")

@app.route("/quotations", methods=["GET","POST"])
def quotations():
    conn = db()
    if request.method == "POST":
        customer_id = int(request.form["customer_id"])
        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")
        q = conn.execute("""INSERT INTO quotations(customer_id,status,created_at,notes)
                            VALUES(?,?,?,?)""",
                         (customer_id, "Sent", datetime.now().isoformat(timespec="seconds"), request.form.get("notes")))
        qid = q.lastrowid
        for pid, qty in zip(product_ids, quantities):
            if int(qty) > 0:
                p = conn.execute("SELECT price FROM products WHERE id=?", (pid,)).fetchone()
                conn.execute("""INSERT INTO quotation_items(quotation_id,product_id,quantity,unit_price)
                                VALUES(?,?,?,?)""", (qid, int(pid), int(qty), p["price"]))
        conn.commit()
        conn.close()
        flash(f"Quotation QT-{qid:05d} created.", "success")
        return redirect(url_for("quotations"))
    qs = conn.execute("""SELECT q.*, c.name customer_name,
                         COALESCE(SUM(qi.quantity*qi.unit_price),0) total
                         FROM quotations q JOIN customers c ON c.id=q.customer_id
                         LEFT JOIN quotation_items qi ON qi.quotation_id=q.id
                         GROUP BY q.id ORDER BY q.id DESC""").fetchall()
    customers = conn.execute("SELECT * FROM customers ORDER BY name").fetchall()
    products = conn.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name").fetchall()
    conn.close()
    return render_template("quotations.html", quotations=qs, customers=customers, products=products)

@app.route("/quotations/<int:qid>/convert", methods=["POST"])
def convert_quote(qid):
    conn = db()
    q = conn.execute("SELECT * FROM quotations WHERE id=?", (qid,)).fetchone()
    items = conn.execute("SELECT * FROM quotation_items WHERE quotation_id=?", (qid,)).fetchall()
    total = sum(i["quantity"]*i["unit_price"] for i in items)
    inv = f"INV-{datetime.now().strftime('%Y%m%d')}-{qid:05d}"
    try:
        sale = conn.execute("""INSERT INTO sales
            (quotation_id,customer_id,invoice_number,status,total,created_at)
            VALUES(?,?,?,?,?,?)""", (qid,q["customer_id"],inv,"Unpaid",total,datetime.now().isoformat(timespec="seconds")))
        sid = sale.lastrowid
        for i in items:
            stock = conn.execute("SELECT stock FROM products WHERE id=?", (i["product_id"],)).fetchone()["stock"]
            if stock < i["quantity"]:
                raise ValueError("Insufficient stock for one or more products.")
            conn.execute("""INSERT INTO sale_items(sale_id,product_id,quantity,unit_price)
                            VALUES(?,?,?,?)""", (sid,i["product_id"],i["quantity"],i["unit_price"]))
            conn.execute("UPDATE products SET stock=stock-? WHERE id=?", (i["quantity"],i["product_id"]))
        conn.execute("UPDATE quotations SET status='Converted' WHERE id=?", (qid,))
        conn.commit()
        flash(f"Invoice {inv} created and stock updated.", "success")
    except Exception as e:
        conn.rollback()
        flash(str(e), "danger")
    finally:
        conn.close()
    return redirect(url_for("quotations"))

@app.route("/sales")
def sales():
    conn = db()
    rows = conn.execute("""SELECT s.*, c.name customer_name FROM sales s
                           JOIN customers c ON c.id=s.customer_id ORDER BY s.id DESC""").fetchall()
    conn.close()
    return render_template("sales.html", sales=rows)

@app.route("/sales/<int:sid>/paid", methods=["POST"])
def mark_paid(sid):
    conn = db(); conn.execute("UPDATE sales SET status='Paid' WHERE id=?", (sid,)); conn.commit(); conn.close()
    flash("Invoice marked as paid.", "success")
    return redirect(url_for("sales"))

@app.route("/api/summary")
def api_summary():
    conn = db()
    data = {
        "sales": conn.execute("SELECT COALESCE(SUM(total),0) FROM sales").fetchone()[0],
        "unpaid": conn.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE status='Unpaid'").fetchone()[0],
        "products": conn.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        "customers": conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    }
    conn.close()
    return jsonify(data)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
