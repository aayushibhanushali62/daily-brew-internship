import csv
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

ORDERS_PATH = "data/orders.csv"
TICKETS_PATH = "data/tickets.csv"
DB_PATH = "data/support.db"


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def database_available():
        return __import__("os").path.exists(DB_PATH)


def read_orders():
        if database_available():
            connection = sqlite3.connect(DB_PATH)
            connection.row_factory = sqlite3.Row
            rows = [dict(row) for row in connection.execute(
                "SELECT * FROM orders"
            )]
            connection.close()
            return rows
        return read_csv(ORDERS_PATH)


def read_tickets():
        if database_available():
            connection = sqlite3.connect(DB_PATH)
            connection.row_factory = sqlite3.Row
            rows = [dict(row) for row in connection.execute(
                "SELECT * FROM tickets"
            )]
            connection.close()
            return rows
        return read_csv(TICKETS_PATH)


def parse_time(value):
    if hasattr(value, "to_pydatetime"):
        return value.to_pydatetime()
    text = str(value).strip().replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def search_orders(query):
    query = str(query).strip().lower()
    if not query:
        if database_available():
            connection = sqlite3.connect(DB_PATH)
            connection.row_factory = sqlite3.Row
            rows = [dict(row) for row in connection.execute(
                "SELECT * FROM orders ORDER BY created_at DESC LIMIT 20"
            )]
            connection.close()
            return rows
        orders = read_csv(ORDERS_PATH)
        return sorted(
            orders, key=lambda order: parse_time(order["created_at"]), reverse=True
        )[:20]

    if database_available():
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row
        identifier = query.upper()
        direct = [dict(row) for row in connection.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (identifier,),
        )]
        if not direct:
            direct = [dict(row) for row in connection.execute(
                "SELECT * FROM orders WHERE awb = ?",
                (identifier,),
            )]
        if not direct:
            direct = [dict(row) for row in connection.execute(
                "SELECT * FROM orders WHERE customer_phone = ?",
                (query,),
            )]
        if direct:
            phones = {row["customer_phone"] for row in direct}
            placeholders = ",".join("?" for _ in phones)
            matched = [dict(row) for row in connection.execute(
                "SELECT * FROM orders WHERE customer_phone IN ({}) "
                "ORDER BY created_at DESC".format(placeholders),
                tuple(phones),
            )]
        else:
            matched = [dict(row) for row in connection.execute(
                "SELECT * FROM orders WHERE customer_phone = ? "
                "ORDER BY created_at DESC",
                (query,),
            )]
        connection.close()
        return matched

    orders = read_csv(ORDERS_PATH)
    matched = [
        order for order in orders
        if query.upper() == order["order_id"].upper()
        or query == order["customer_phone"]
        or query.upper() == order["awb"].upper()
    ]
    if matched:
        phones = {order["customer_phone"] for order in matched}
        matched = [order for order in orders if order["customer_phone"] in phones]
    return sorted(matched, key=lambda order: parse_time(order["created_at"]), reverse=True)


def shipped_over_7_days(order, now=None):
    if order["status"] != "shipped":
        return False
    now = now or datetime.now()
    created = parse_time(order["created_at"])
    return created < now - timedelta(days=7)


def latest_orders_by_phone(phones):
    phones = {str(phone) for phone in phones}
    if not phones:
        return {}
    if not database_available():
        orders = read_csv(ORDERS_PATH)
        latest = {}
        for order in sorted(
            orders, key=lambda row: parse_time(row["created_at"]), reverse=True
        ):
            latest.setdefault(str(order["customer_phone"]), order)
        return {phone: latest[phone] for phone in phones if phone in latest}

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    placeholders = ",".join("?" for _ in phones)
    rows = connection.execute(
        "SELECT * FROM orders WHERE customer_phone IN ({}) "
        "ORDER BY customer_phone, created_at DESC".format(placeholders),
        tuple(phones),
    )
    latest = {}
    for row in rows:
        order = dict(row)
        latest.setdefault(str(order["customer_phone"]), order)
    connection.close()
    return latest


def overdue_order_count(now=None):
    now = now or datetime.now()
    cutoff = (now - timedelta(days=7)).isoformat()
    if not database_available():
        return sum(
            order["status"] == "shipped"
            and parse_time(order["created_at"]) < now - timedelta(days=7)
            for order in read_csv(ORDERS_PATH)
        )

    connection = sqlite3.connect(DB_PATH)
    try:
        return connection.execute(
            "SELECT COUNT(*) FROM orders "
            "WHERE status = 'shipped' AND created_at < ?",
            (cutoff,),
        ).fetchone()[0]
    finally:
        connection.close()


def suggested_reply(order):
    if not order:
        return "I cannot find an order linked to this customer. Please ask for the order number or AWB."
    status = order["status"]
    if status == "packed":
        return "Hi, your order is packed and is being prepared for dispatch. It should ship in 1–2 business days."
    if status == "shipped":
        return "Hi, your order has shipped via {} with AWB {}. Delivery usually takes 3–7 business days from dispatch.".format(
            order["courier"] or "the courier",
            order["awb"] or "not available",
        )
    if status == "delivered":
        return "Hi, our records show that your order was delivered. If you cannot find it, please share the delivery location and we will help."
    if status == "returned":
        return "Hi, our records show that this order was returned. Please share which resolution you prefer: replacement or refund."
    return "Hi, we are checking your order status. Please allow our support team to review it."


def open_ticket_counts(tickets):
    counts = {}
    for ticket in tickets:
        if ticket["status"] == "open":
            counts[ticket["customer_phone"]] = counts.get(ticket["customer_phone"], 0) + 1
    return counts


def filter_tickets(tickets, query="", related_phones=()):
    query = str(query).strip().lower()
    related_phones = {str(phone) for phone in related_phones}
    if not query and not related_phones:
        return [ticket for ticket in tickets if ticket["status"].lower() == "open"]
    return [
        ticket for ticket in tickets
        if query and (
            query in ticket["ticket_id"].lower()
            or query in ticket["customer_phone"].lower()
            or query in ticket["message"].lower()
        )
        or str(ticket["customer_phone"]) in related_phones
    ]


def log_reply(ticket_id, body, db_path=DB_PATH):
    body = str(body).strip()
    if not body:
        raise ValueError("Reply cannot be empty.")
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS reply_log (
                reply_id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL,
                body TEXT NOT NULL,
                logged_at TEXT NOT NULL
            )"""
        )
        cursor = connection.execute(
            "INSERT INTO reply_log (ticket_id, body, logged_at) VALUES (?, ?, ?)",
            (ticket_id, body, datetime.now().isoformat(timespec="seconds")),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def ticket_rows():
    tickets = read_tickets()
    counts = open_ticket_counts(tickets)
    orders_by_phone = latest_orders_by_phone(
        ticket["customer_phone"] for ticket in tickets
    )
    rows = []
    for ticket in tickets:
        if ticket["status"] != "open":
            continue
        latest = orders_by_phone.get(str(ticket["customer_phone"]))
        rows.append({
            "ticket": ticket,
            "latest_order": latest,
            "suggested_reply": suggested_reply(latest),
            "multiple_open_tickets": counts[ticket["customer_phone"]] > 1,
            "overdue": bool(latest and shipped_over_7_days(latest)),
        })
    return rows


PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Daily Brew Support</title><style>
*{{box-sizing:border-box}}
body{{font-family:Georgia,"Times New Roman",serif;margin:0;background:#f7f3e8;color:#173f2d}}
.announcement{{background:#173f2d;color:#fff;text-align:center;padding:8px 12px;font-family:Arial,sans-serif;font-size:13px}}
.announcement b{{color:#dce99a}}
header{{background:#fffdf7;border-bottom:1px solid #ded8c8;padding:18px 24px}}
.brand{{font-size:28px;font-weight:bold;letter-spacing:-1px}}.brand span{{font-style:italic;color:#5d7d2d}}
main{{padding:24px;max-width:1180px;margin:auto}}
.intro{{display:flex;justify-content:space-between;align-items:end;gap:16px;margin-bottom:18px}}
h1,h2{{font-family:Georgia,"Times New Roman",serif}}h1{{font-size:42px;line-height:1;margin:0}}h2{{font-size:28px;margin:28px 0 12px}}
.search{{display:flex;gap:8px;width:min(520px,100%)}}input{{flex:1;padding:13px 14px;border:1px solid #cfc8b6;border-radius:999px;background:#fff;min-width:0;font-family:Arial,sans-serif}}
button{{padding:13px 18px;background:#173f2d;color:white;border:0;border-radius:999px;font-weight:bold;font-family:Arial,sans-serif}}
.ticket{{background:#fff;border-radius:16px;padding:18px;margin:12px 0;border:1px solid #ded8c8;box-shadow:0 5px 18px rgba(23,63,45,.06)}}
.ticket-head{{display:flex;justify-content:space-between;gap:12px;font-family:Arial,sans-serif}}.ticket-meta{{color:#607066}}
.flags{{display:inline-block;margin-left:6px;color:#8b3b23;background:#f5dfd2;border-radius:999px;padding:5px 9px;font-size:12px;font-weight:bold}}
.reply{{width:100%;min-height:88px;padding:11px;border:1px solid #cfc8b6;border-radius:10px;background:#fcfaf4;font-family:Arial,sans-serif;resize:vertical}}
.table-wrap{{overflow-x:auto;border:1px solid #ded8c8;border-radius:16px;background:#fff}}
table{{border-collapse:collapse;width:100%;font-family:Arial,sans-serif}}th{{background:#173f2d;color:#fff;text-align:left;font-size:12px;text-transform:uppercase;letter-spacing:.05em}}
th,td{{padding:12px;border-bottom:1px solid #ece7da}}td{{font-size:14px}}
@media(max-width:700px){{header{{padding:14px 16px}}main{{padding:16px}}.intro{{display:block}}h1{{font-size:34px;margin-bottom:16px}}.search{{width:100%}}.ticket-head{{display:block}}}}
</style></head><body>
<div class="announcement"><b>Daily Brew support desk</b> &nbsp; · &nbsp; Ships in 1–2 working days</div>
<header><div class="brand">DAILY <span>BREW</span></div></header><main>
<div class="intro"><h1>Support orders</h1><form class="search"><input name="q" placeholder="Phone, order ID or AWB" value="{q}"><button type="submit">Search</button></form></div>
<h2>Open tickets</h2>{ticket_html}
<h2>Customer orders</h2><div class="table-wrap"><table><thead><tr><th>Order</th><th>Customer</th><th>Status</th><th>Courier/AWB</th><th>Created</th><th>Flag</th></tr></thead>
<tbody>{order_html}</tbody></table></div></main></body></html>"""


def escape(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path not in ("/", "/api/search"):
            self.send_error(404)
            return
        query = parse_qs(parsed.query).get("q", [""])[0].strip()
        if parsed.path == "/api/search":
            data = search_orders(query) if query else []
            body = json.dumps(data).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        ticket_html = ""
        for row in ticket_rows():
            ticket = row["ticket"]
            latest = row["latest_order"]
            flags = []
            if row["multiple_open_tickets"]:
                flags.append("multiple open tickets")
            if row["overdue"]:
                flags.append("shipped over 7 days")
            flag_text = " <span class=\"flags\">[{}]</span>".format(" | ".join(flags)) if flags else ""
            order_text = ""
            if latest:
                order_text = "{} · {} · {}".format(latest["order_id"], latest["status"], latest["created_at"])
            ticket_html += '<div class="ticket"><b>{}</b> · {} · {}{}<p>{}</p><textarea class="reply">{}</textarea></div>'.format(
                escape(ticket["ticket_id"]), escape(ticket["customer_phone"]), escape(ticket["channel"]),
                flag_text, escape(order_text), escape(row["suggested_reply"]),
            )

        order_html = ""
        orders = search_orders(query)
        for order in orders:
            flag = "shipped over 7 days" if shipped_over_7_days(order) else ""
            order_html += "<tr><td>{}</td><td>{}<br>{}</td><td>{}</td><td>{}<br>{}</td><td>{}</td><td>{}</td></tr>".format(
                escape(order["order_id"]), escape(order["customer_name"]), escape(order["customer_phone"]),
                escape(order["status"]), escape(order["courier"]), escape(order["awb"]),
                escape(order["created_at"]), escape(flag),
            )
        body = PAGE.format(q=escape(query), ticket_html=ticket_html, order_html=order_html).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def cli(query):
    orders = search_orders(query)
    if not orders:
        print("No orders found.")
        return
    print("Newest-first customer orders:")
    for order in orders:
        flag = "  [FLAG: shipped over 7 days]" if shipped_over_7_days(order) else ""
        print("{} | {} | {} | {} | {}{}".format(
            order["order_id"], order["created_at"], order["status"],
            order["courier"], order["awb"], flag,
        ))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli(" ".join(sys.argv[1:]))
    else:
        print("Serving http://127.0.0.1:8000")
        HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
