import sqlite3
from contextlib import closing
from pathlib import Path

DB = Path(__file__).parent / "data" / "orders.db"
# Fake orders for the lab: id, customer, item, status.
ORDERS = [
    ("O-5001", "C-1042", "Team plan, 3 seats", "paid"),
    ("O-5002", "C-1045", "Team plan, 2 seats", "paid"),
    ("O-5003", "C-1044", "Business plan, SSO add-on", "refunded"),
    ("O-5004", "C-1046", "Business plan, 12 seats", "overdue"),
    ("O-5005", "C-1045", "Extra storage, 50 GB", "pending"),
]
COLUMNS = "SELECT id, customer, item, status FROM orders"


def build():
    DB.unlink(missing_ok=True)
    with closing(sqlite3.connect(DB)) as conn:
        conn.execute("CREATE TABLE orders"
                     " (id TEXT, customer TEXT, item TEXT, status TEXT)")
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)",
                         ORDERS)
        conn.commit()


def find_naive(order_id):
    # The model's text is pasted into the SQL itself.
    sql = f"{COLUMNS} WHERE id = '{order_id}'"
    with closing(sqlite3.connect(DB)) as conn:
        return conn.execute(sql).fetchall()


def find_safe(order_id, customer):
    # Read-only: this connection cannot change the file at all.
    read_only = DB.as_uri() + "?mode=ro"
    # The ? marks are values. SQLite never reads them as SQL.
    sql = f"{COLUMNS} WHERE id = ? AND customer = ?"
    values = (order_id, customer)
    if customer is None:
        # Staff may see every customer's orders.
        sql = f"{COLUMNS} WHERE id = ?"
        values = (order_id,)
    with closing(sqlite3.connect(read_only, uri=True)) as conn:
        return conn.execute(sql, values).fetchall()


if __name__ == "__main__":
    build()
    print(f"{len(ORDERS)} orders written to data/orders.db")
