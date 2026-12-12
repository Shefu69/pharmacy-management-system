"""Run once: python init_db.py
Creates database, tables, and default admin login: admin / admin123"""
import mysql.connector
from werkzeug.security import generate_password_hash
from config import DB_CONFIG


def main():
    cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    conn = mysql.connector.connect(**cfg)
    cur = conn.cursor()

    with open("schema.sql", encoding="utf-8") as f:
        sql = f.read()
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        cur.execute(stmt)
    conn.commit()
    cur.execute(f"USE {DB_CONFIG['database']}")

    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (username, password_hash, full_name) VALUES (%s,%s,%s)",
            ("admin", generate_password_hash("admin123"), "Admin"),
        )

        suppliers = [
            ("ABC Pharma", "01712345678", "abc@pharma.com"),
            ("Medico Ltd.", "01787654321", "medic@ltd.com"),
            ("Health Care Co.", "01811223344", "health@care.com"),
        ]
        cur.executemany(
            "INSERT INTO suppliers (name, contact, email) VALUES (%s,%s,%s)", suppliers
        )

        medicines = [
            ("Paracetamol", "Painkiller", 10.00, 100, "2026-12-31", 1),
            ("Amoxicillin", "Antibiotic", 25.00, 5, "2026-06-30", 2),
            ("Vitamin C", "Supplement", 15.00, 60, "2027-12-31", 3),
            ("Aspirin", "Painkiller", 12.00, 50, "2027-07-15", 1),
            ("Vitamin D", "Supplement", 20.00, 2, "2026-08-28", 3),
        ]
        cur.executemany(
            "INSERT INTO medicines (name, category, price, stock, expiry_date, supplier_id)"
            " VALUES (%s,%s,%s,%s,%s,%s)",
            medicines,
        )
        cur.execute(
            "INSERT INTO activities (message, kind) VALUES ('Demo data loaded','info')"
        )
        conn.commit()
        print("Demo data added. Login: admin / admin123")
    else:
        print("Database already exists.")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()