import os

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "pharmacy_db"),
}

SECRET_KEY = os.getenv("SECRET_KEY", "root34")


EXPIRY_ALERT_DAYS = 90

LOW_STOCK_LIMIT = 10