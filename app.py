from datetime import date, timedelta
from functools import wraps

import mysql.connector
from flask import (Flask, flash, jsonify, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from config import DB_CONFIG, EXPIRY_ALERT_DAYS, LOW_STOCK_LIMIT, SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ---------------------------------------------------------------- helpers
def get_db():
    return mysql.connector.connect(**DB_CONFIG)


def query(sql, params=(), one=False, commit=False):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    if commit:
        conn.commit()
        result = cur.lastrowid
    else:
        result = cur.fetchone() if one else cur.fetchall()
    cur.close()
    conn.close()
    return result


def log_activity(message, kind="info"):
    query("INSERT INTO activities (message, kind) VALUES (%s,%s)",
          (message, kind), commit=True)


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def time_ago(dt):
    from datetime import datetime
    diff = datetime.now() - dt
    s = int(diff.total_seconds())
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{s // 60} minutes ago"
    if s < 86400:
        return f"{s // 3600} hours ago"
    return f"{s // 86400} days ago"


def stock_status(stock, expiry):
    """Inventory status: Expired Soon / Low Stock / Available"""
    if expiry and expiry <= date.today() + timedelta(days=EXPIRY_ALERT_DAYS):
        return "Expired Soon", "danger"
    if stock <= LOW_STOCK_LIMIT:
        return "Low Stock", "warning"
    return "Available", "success"


@app.context_processor
def inject_globals():
    return {"current_user": session.get("full_name", "Admin")}


@app.template_filter("money")
def money(v):
    return f"{float(v or 0):,.2f}"


# ------------------------------------------------------------------- auth
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        user = query("SELECT * FROM users WHERE username=%s",
                     (request.form["username"].strip(),), one=True)
        if user and check_password_hash(user["password_hash"],
                                        request.form["password"]):
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password!", "error")
    return render_template("login.html")


@app.route("/forgot-password")
def forgot_password():
    flash("Please contact Admin-for password reset.", "info")
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# -------------------------------------------------------------- dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    total_medicines = query("SELECT COUNT(*) c FROM medicines", one=True)["c"]
    total_sales = query("SELECT COALESCE(SUM(total),0) s FROM sales",
                        one=True)["s"]
    low_stock = query("SELECT COUNT(*) c FROM medicines WHERE stock<=%s",
                      (LOW_STOCK_LIMIT,), one=True)["c"]
    total_suppliers = query("SELECT COUNT(*) c FROM suppliers", one=True)["c"]

    
    rows = query("""
        SELECT DATE_FORMAT(sale_date,'%Y-%m') ym, DATE_FORMAT(sale_date,'%b') m,
               SUM(total) s
        FROM sales
        WHERE sale_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
        GROUP BY ym, m ORDER BY ym
    """)
    chart = {"labels": [r["m"] for r in rows],
             "points": [float(r["s"]) for r in rows]}

    acts = query("SELECT * FROM activities ORDER BY id DESC LIMIT 5")
    for a in acts:
        a["ago"] = time_ago(a["created_at"])

    return render_template("dashboard.html", active="dashboard",
                           total_medicines=total_medicines,
                           total_sales=total_sales, low_stock=low_stock,
                           total_suppliers=total_suppliers, chart=chart,
                           activities=acts)


# --------------------------------------------------------------- medicines
@app.route("/medicines")
@login_required
def medicines():
    q = request.args.get("q", "").strip()
    if q:
        items = query("SELECT * FROM medicines WHERE name LIKE %s OR category LIKE %s ORDER BY id",
                      (f"%{q}%", f"%{q}%"))
    else:
        items = query("SELECT * FROM medicines ORDER BY id")
    suppliers = query("SELECT id, name FROM suppliers ORDER BY name")
    return render_template("medicines.html", active="medicines", items=items,
                           q=q, suppliers=suppliers)


@app.route("/medicines/save", methods=["POST"])
@login_required
def medicine_save():
    f = request.form
    data = (f["name"].strip(), f["category"].strip(), f["price"], f["stock"],
            f["expiry_date"] or None, f.get("supplier_id") or None)
    if f.get("id"):
        query("""UPDATE medicines SET name=%s, category=%s, price=%s, stock=%s,
                 expiry_date=%s, supplier_id=%s WHERE id=%s""",
              data + (f["id"],), commit=True)
        flash("Medicine updated successfully.", "success")
    else:
        query("""INSERT INTO medicines (name, category, price, stock,
                 expiry_date, supplier_id) VALUES (%s,%s,%s,%s,%s,%s)""",
              data, commit=True)
        log_activity(f"Medicine added: {data[0]}", "medicine")
        flash("New medicine added successfully.", "success")
    return redirect(url_for("medicines"))


@app.route("/medicines/delete/<int:mid>", methods=["POST"])
@login_required
def medicine_delete(mid):
    try:
        query("DELETE FROM medicines WHERE id=%s", (mid,), commit=True)
        flash("Medicine deleted successfully.", "success")
    except mysql.connector.Error:
        flash("Records of sales/purchases exist for this medicine, hence it cannot be deleted.", "error")
    return redirect(url_for("medicines"))


# --------------------------------------------------------------- suppliers
@app.route("/suppliers")
@login_required
def suppliers():
    q = request.args.get("q", "").strip()
    if q:
        items = query("SELECT * FROM suppliers WHERE name LIKE %s OR email LIKE %s OR contact LIKE %s ORDER BY id",
                      (f"%{q}%",) * 3)
    else:
        items = query("SELECT * FROM suppliers ORDER BY id")
    return render_template("suppliers.html", active="suppliers", items=items,
                           q=q)


@app.route("/suppliers/save", methods=["POST"])
@login_required
def supplier_save():
    f = request.form
    data = (f["name"].strip(), f["contact"].strip(), f["email"].strip())
    if f.get("id"):
        query("UPDATE suppliers SET name=%s, contact=%s, email=%s WHERE id=%s",
              data + (f["id"],), commit=True)
        flash("Supplier updated successfully.", "success")
    else:
        query("INSERT INTO suppliers (name, contact, email) VALUES (%s,%s,%s)",
              data, commit=True)
        flash("New supplier added successfully.", "success")
    return redirect(url_for("suppliers"))


@app.route("/suppliers/delete/<int:sid>", methods=["POST"])
@login_required
def supplier_delete(sid):
    try:
        query("DELETE FROM suppliers WHERE id=%s", (sid,), commit=True)
        flash("Supplier deleted successfully.", "success")
    except mysql.connector.Error:
        flash("Records of purchases exist for this supplier, hence it cannot be deleted.", "error")
    return redirect(url_for("suppliers"))


# --------------------------------------------------------------- purchases
@app.route("/purchases", methods=["GET", "POST"])
@login_required
def purchases():
    if request.method == "POST":
        f = request.form
        qty = int(f["quantity"])
        cost = float(f["unit_cost"])
        total = qty * cost
        query("""INSERT INTO purchases (supplier_id, medicine_id, quantity,
                 unit_cost, total) VALUES (%s,%s,%s,%s,%s)""",
              (f["supplier_id"], f["medicine_id"], qty, cost, total),
              commit=True)
        query("UPDATE medicines SET stock = stock + %s WHERE id=%s",
              (qty, f["medicine_id"]), commit=True)
        sup = query("SELECT name FROM suppliers WHERE id=%s",
                    (f["supplier_id"],), one=True)
        log_activity(f"Purchase recorded: {sup['name']}", "purchase")
        flash("Purchase recorded and stock updated.", "success")
        return redirect(url_for("purchases"))

    items = query("""
        SELECT p.*, s.name supplier, m.name medicine
        FROM purchases p
        JOIN suppliers s ON s.id=p.supplier_id
        JOIN medicines m ON m.id=p.medicine_id
        ORDER BY p.id DESC LIMIT 100""")
    return render_template("purchases.html", active="purchases", items=items,
                           suppliers=query("SELECT id,name FROM suppliers ORDER BY name"),
                           medicines=query("SELECT id,name FROM medicines ORDER BY name"))


# ------------------------------------------------------------------- sales
@app.route("/sales")
@login_required
def sales():
    meds = query("SELECT id, name, price, stock FROM medicines WHERE stock>0 ORDER BY name")
    for m in meds:
        m["price"] = float(m["price"])
    return render_template("sales.html", active="sales", meds=meds)


@app.route("/sales/generate", methods=["POST"])
@login_required
def generate_bill():
    """JSON: {items: [{id, qty}, ...]}"""
    items = (request.get_json() or {}).get("items", [])
    if not items:
        return jsonify(ok=False, error="Empty bill"), 400

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        lines, grand = [], 0
        for it in items:
            cur.execute("SELECT * FROM medicines WHERE id=%s FOR UPDATE",
                        (it["id"],))
            m = cur.fetchone()
            qty = int(it["qty"])
            if not m or qty <= 0:
                raise ValueError("Invalid item")
            if m["stock"] < qty:
                raise ValueError(f"{m['name']}-There are only {m['stock']} units available.")
            line_total = float(m["price"]) * qty
            grand += line_total
            lines.append((m, qty, line_total))

        cur.execute("INSERT INTO sales (total, user_id) VALUES (%s,%s)",
                    (grand, session["user_id"]))
        sale_id = cur.lastrowid
        for m, qty, lt in lines:
            cur.execute("""INSERT INTO sale_items (sale_id, medicine_id,
                           quantity, price, total) VALUES (%s,%s,%s,%s,%s)""",
                        (sale_id, m["id"], qty, m["price"], lt))
            cur.execute("UPDATE medicines SET stock = stock - %s WHERE id=%s",
                        (qty, m["id"]))
        cur.execute("INSERT INTO activities (message, kind) VALUES (%s,'sale')",
                    (f"New sale: ৳ {grand:,.0f}",))
        conn.commit()
        return jsonify(ok=True, url=url_for("invoice", sale_id=sale_id))
    except ValueError as e:
        conn.rollback()
        return jsonify(ok=False, error=str(e)), 400
    finally:
        cur.close()
        conn.close()


@app.route("/invoice/<int:sale_id>")
@login_required
def invoice(sale_id):
    sale = query("SELECT * FROM sales WHERE id=%s", (sale_id,), one=True)
    if not sale:
        return redirect(url_for("sales"))
    lines = query("""SELECT si.*, m.name FROM sale_items si
                     JOIN medicines m ON m.id=si.medicine_id
                     WHERE si.sale_id=%s""", (sale_id,))
    return render_template("invoice.html", sale=sale, lines=lines)


# --------------------------------------------------------------- inventory
@app.route("/inventory")
@login_required
def inventory():
    meds = query("SELECT * FROM medicines ORDER BY expiry_date, stock")
    low = expiring = 0
    for m in meds:
        m["status"], m["badge"] = stock_status(m["stock"], m["expiry_date"])
        if m["stock"] <= LOW_STOCK_LIMIT:
            low += 1
        if m["expiry_date"] and m["expiry_date"] <= date.today() + timedelta(days=EXPIRY_ALERT_DAYS):
            expiring += 1
    return render_template("inventory.html", active="inventory", items=meds,
                           low=low, expiring=expiring)


# ----------------------------------------------------------------- reports
@app.route("/reports")
@login_required
def reports():
    start = request.args.get("start") or (date.today() - timedelta(days=30)).isoformat()
    end = request.args.get("end") or date.today().isoformat()

    daily = query("""SELECT DATE(sale_date) d, COUNT(*) bills, SUM(total) total
                     FROM sales WHERE DATE(sale_date) BETWEEN %s AND %s
                     GROUP BY d ORDER BY d DESC""", (start, end))
    top = query("""SELECT m.name, SUM(si.quantity) qty, SUM(si.total) total
                   FROM sale_items si
                   JOIN sales s ON s.id=si.sale_id
                   JOIN medicines m ON m.id=si.medicine_id
                   WHERE DATE(s.sale_date) BETWEEN %s AND %s
                   GROUP BY m.id, m.name ORDER BY qty DESC LIMIT 5""",
                (start, end))
    summary = query("""SELECT COUNT(*) bills, COALESCE(SUM(total),0) total
                       FROM sales WHERE DATE(sale_date) BETWEEN %s AND %s""",
                    (start, end), one=True)
    purchase_total = query("""SELECT COALESCE(SUM(total),0) t FROM purchases
                              WHERE DATE(purchase_date) BETWEEN %s AND %s""",
                           (start, end), one=True)["t"]
    return render_template("reports.html", active="reports", daily=daily,
                           top=top, summary=summary,
                           purchase_total=purchase_total, start=start, end=end)


if __name__ == "__main__":
    app.run(debug=True)