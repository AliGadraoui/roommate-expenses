from app.database import get_connection


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)

    # EXPENSES TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            paid_by INTEGER NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (paid_by) REFERENCES users(id)
        )
    """)

    # SUBSCRIPTION OCCURRENCES (MONTHLY)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subscription_occurrences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subscription_id INTEGER NOT NULL,
            month TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'unpaid',
            paid_by INTEGER,
            FOREIGN KEY (subscription_id) REFERENCES subscriptions(id),
            FOREIGN KEY (paid_by) REFERENCES users(id)
        )
    """)
