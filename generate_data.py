import csv
import random
from datetime import datetime, timedelta
import sqlite3

random.seed(2026)

names = ["Asha R", "Rohit K", "Meera S", "Ishaan P", "Naina B", "Kabir D", "Zoya A", "Vikram N"]
items = ["Cold Brew 6-pack x1", "Beans 250g x2", "Instant Coffee x3", "Hazelnut Cold Brew x6", "Cold Brew 6-pack x2"]
statuses = ["packed", "shipped", "delivered", "returned"]
couriers = ["Delhivery", "BlueDart", "Ekart", "Ecom Express"]
base = datetime(2026, 11, 1, 9, 0)

orders = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", "540"],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", "798"],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", "747"],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", "540"],
]

for index in range(996):
    number = index + 10235
    name = names[index % len(names)]
    phone = "987650{:04d}".format((index % 180) + 1)
    created = base + timedelta(minutes=index * 37)
    status = random.choices(statuses, weights=[20, 25, 48, 7])[0]
    courier = random.choice(couriers) if status != "packed" else ""
    awb = "AWB{:07d}".format(9000000 + index) if courier else ""
    pincode = str(random.choice(["560034", "400050", "110017", "560076", "600034", "201301"]))
    item = random.choice(items)
    total = str(random.choice([540, 747, 798, 1080, 1620]))
    orders.append([
        "DB{:05d}".format(number),
        phone,
        name,
        created.strftime("%Y-%m-%dT%H:%M:%S"),
        status,
        courier,
        awb,
        pincode,
        item,
        total,
    ])

with open("data/orders.csv", "w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["order_id", "customer_phone", "customer_name", "created_at", "status", "courier", "awb", "pincode", "items", "total"])
    writer.writerows(orders)

tickets = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

for index in range(998):
    phone = "987650{:04d}".format((index % 180) + 1)
    ticket_status = "open" if index % 4 == 0 else "closed"
    channel = "whatsapp" if index % 2 == 0 else "email"
    tickets.append([
        "T{:05d}".format(503 + index),
        phone,
        (base + timedelta(hours=index * 3)).strftime("%Y-%m-%dT%H:%M:%S"),
        channel,
        "where is my order?" if index % 3 else "Can you update me on my shipment?",
        ticket_status,
    ])

with open("data/tickets.csv", "w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["ticket_id", "customer_phone", "created_at", "channel", "message", "status"])
    writer.writerows(tickets)

def write_sqlite():
    connection = sqlite3.connect("data/support.db")
    connection.execute("DROP TABLE IF EXISTS orders")
    connection.execute("DROP TABLE IF EXISTS tickets")
    connection.execute(
        """CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,
            customer_phone TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            courier TEXT,
            awb TEXT,
            pincode TEXT,
            items TEXT,
            total TEXT
        )"""
    )
    connection.execute(
        """CREATE TABLE tickets (
            ticket_id TEXT PRIMARY KEY,
            customer_phone TEXT NOT NULL,
            created_at TEXT NOT NULL,
            channel TEXT,
            message TEXT,
            status TEXT
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS reply_log (
            reply_id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT NOT NULL,
            body TEXT NOT NULL,
            logged_at TEXT NOT NULL
        )"""
    )
    connection.execute(
        "CREATE INDEX idx_orders_phone ON orders(customer_phone)"
    )
    connection.execute(
        "CREATE INDEX idx_orders_order_id ON orders(order_id)"
    )
    connection.execute(
        "CREATE INDEX idx_orders_awb ON orders(awb)"
    )
    connection.execute(
        "CREATE INDEX idx_orders_phone_created ON orders(customer_phone, created_at DESC)"
    )
    connection.execute(
        "CREATE INDEX idx_orders_status_created ON orders(status, created_at)"
    )
    connection.execute(
        "CREATE INDEX idx_orders_created ON orders(created_at DESC)"
    )
    connection.execute(
        "CREATE INDEX idx_tickets_phone_status ON tickets(customer_phone, status)"
    )

    connection.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        orders,
    )
    connection.executemany(
        "INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?)",
        tickets,
    )
    connection.commit()
    connection.close()


write_sqlite()
print("generated", len(orders), "orders and", len(tickets), "tickets")
