import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash

# --- App Setup ---
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret")

DB_PATH = os.path.join(os.path.dirname(__file__), "vendors.db")

VALID_MODES = ["Cash", "Card", "EFT", "Mobile Wallet"]

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS vendors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        contact TEXT
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vendor_id INTEGER,
        payment_mode TEXT,
        FOREIGN KEY (vendor_id) REFERENCES vendors(id)
    )
    """)
    conn.commit()
    conn.close()

@app.before_first_request
def _startup():
    init_db()

# --- Routes ---
@app.route("/")
def index():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT v.id, v.name, v.contact, p.payment_mode
        FROM vendors v
        LEFT JOIN payments p ON v.id = p.vendor_id
        ORDER BY v.id DESC
    """)
    vendors = cur.fetchall()
    conn.close()
    return render_template("index.html", vendors=vendors)

@app.route("/add", methods=["GET", "POST"])
def add_vendor():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        contact = request.form.get("contact", "").strip()
        payment_mode = request.form.get("payment_mode", "").strip()

        if not name:
            flash("Vendor name is required.", "error")
            return redirect(url_for("add_vendor"))
        if payment_mode not in VALID_MODES:
            flash(f"Invalid payment mode. Choose from {VALID_MODES}.", "error")
            return redirect(url_for("add_vendor"))

        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("INSERT INTO vendors (name, contact) VALUES (?, ?)", (name, contact))
            vendor_id = cur.lastrowid
            cur.execute("INSERT INTO payments (vendor_id, payment_mode) VALUES (?, ?)", (vendor_id, payment_mode))
            conn.commit()
            conn.close()
            flash(f"Vendor '{name}' added with payment mode: {payment_mode}.", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash(f"Vendor '{name}' already exists.", "warning")
            return redirect(url_for("add_vendor"))
        except Exception as e:
            flash(f"Error: {e}", "error")
            return redirect(url_for("add_vendor"))
    return render_template("add_vendor.html", modes=VALID_MODES)

@app.route("/delete/<int:vendor_id>", methods=["POST"])
def delete_vendor(vendor_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM payments WHERE vendor_id = ?", (vendor_id,))
    cur.execute("DELETE FROM vendors WHERE id = ?", (vendor_id,))
    conn.commit()
    conn.close()
    flash("Vendor deleted.", "success")
    return redirect(url_for("index"))

if __name__ == "__main__":
    # Replit/hosted environments typically provide PORT env var
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
