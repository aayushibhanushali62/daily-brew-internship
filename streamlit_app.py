import sqlite3
from datetime import datetime

import pandas as pd
import streamlit as st

from support_tool import (
    DB_PATH,
    filter_tickets,
    log_reply,
    open_ticket_counts,
    shipped_over_7_days,
    suggested_reply,
)


st.set_page_config(
    page_title="Daily Brew Support",
    page_icon="DB",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp { background: #f7f3e8; color: #173f2d; }
    h1, h2, h3 { color: #173f2d; }
    .announcement {
        background: #173f2d; color: white; text-align: center;
        padding: 8px 16px; border-radius: 999px; margin-bottom: 12px;
    }
    div[data-testid="stDataFrame"] {
        border: 1px solid #ded8c8; border-radius: 14px;
        background: white;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=10)
def load_orders():
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query("SELECT * FROM orders", connection)


@st.cache_data(ttl=10)
def load_tickets():
    with sqlite3.connect(DB_PATH) as connection:
        return pd.read_sql_query("SELECT * FROM tickets", connection)


def latest_logged_reply(ticket_id):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS reply_log (
                reply_id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL,
                body TEXT NOT NULL,
                logged_at TEXT NOT NULL
            )"""
        )
        row = connection.execute(
            """SELECT body, logged_at FROM reply_log
               WHERE ticket_id = ? ORDER BY reply_id DESC LIMIT 1""",
            (ticket_id,),
        ).fetchone()
    return row


def search_orders(orders, query):
    query = str(query).strip()
    if not query:
        return orders.head(20).copy()

    lowered = query.lower()
    direct = orders[
        orders["order_id"].str.lower().str.contains(lowered, na=False)
        | orders["awb"].fillna("").str.lower().str.contains(lowered, na=False)
        | (orders["customer_phone"].astype(str) == query)
    ]

    if direct.empty:
        direct = orders[
            orders["customer_phone"].astype(str).str.contains(query, na=False)
        ]

    if direct.empty:
        return direct

    phones = direct["customer_phone"].unique()
    customer_orders = orders[
        orders["customer_phone"].isin(phones)
    ].copy()
    customer_orders["created_at"] = pd.to_datetime(
        customer_orders["created_at"]
    )
    return customer_orders.sort_values(
        "created_at", ascending=False
    )


orders = load_orders()
tickets = load_tickets()

st.markdown(
    '<div class="announcement"><b>Daily Brew support desk</b>'
    ' · Ships in 1–2 working days</div>',
    unsafe_allow_html=True,
)
st.title("Support orders")

with st.form("support_search"):
    st.text_input(
        "Search orders and tickets",
        placeholder="Phone, order ID, AWB, ticket ID, or ticket text",
        key="support_search_query",
    )
    st.form_submit_button("Search")

query = st.session_state.get("support_search_query", "")

order_results = search_orders(orders, query)

st.subheader("Open tickets")
all_ticket_rows = tickets.to_dict("records")
related_phones = (
    order_results["customer_phone"].astype(str).unique().tolist()
    if query.strip() else []
)
ticket_results = filter_tickets(
    all_ticket_rows,
    query=query,
    related_phones=related_phones,
)
counts = open_ticket_counts([
    ticket for ticket in all_ticket_rows
    if ticket["status"].lower() == "open"
])

if not ticket_results:
    st.info("No matching tickets. Search by ticket ID, customer phone, or words from the ticket message.")
else:
    st.caption("{} matching ticket(s)".format(len(ticket_results)))
    page_size = 25
    page_count = (len(ticket_results) + page_size - 1) // page_size
    page = st.selectbox("Ticket page", range(1, page_count + 1))
    start = (page - 1) * page_size
    for ticket in ticket_results[start:start + page_size]:
        phone = ticket["customer_phone"]
        customer_orders = orders[
            orders["customer_phone"].astype(str) == str(phone)
        ].copy()

        if customer_orders.empty:
            latest = None
        else:
            customer_orders["created_at"] = pd.to_datetime(
                customer_orders["created_at"]
            )
            latest_row = customer_orders.sort_values(
                "created_at", ascending=False
            ).iloc[0]
            latest = latest_row.to_dict()

        flags = []
        if counts.get(phone, 0) > 1:
            flags.append("Multiple open tickets")
        if latest and shipped_over_7_days(latest):
            flags.append("Shipped over 7 days")
        flag_text = " · ".join(flags) if flags else "No active flags"

        latest_text = "No linked order found"
        if latest:
            latest_text = (
                f"{latest['order_id']} · {latest['status']} · "
                f"{latest['created_at']}"
            )

        st.markdown(
            f"**{ticket['ticket_id']}** · {phone} · "
            f"{ticket['channel']} · {ticket['status']} · **{flag_text}**"
        )
        st.write(ticket["message"])
        st.caption(latest_text)
        previous_reply = latest_logged_reply(ticket["ticket_id"])
        if previous_reply:
            st.caption("Last locally logged reply: {}".format(previous_reply[0]))
        if ticket["status"].lower() == "open":
            with st.form("reply_form_" + ticket["ticket_id"]):
                reply_text = st.text_area(
                    "Edit suggested reply",
                    value=suggested_reply(latest),
                    height=90,
                    key="reply_" + ticket["ticket_id"],
                )
                submitted = st.form_submit_button("Log reply (demo only)")
            if submitted:
                try:
                    reply_id = log_reply(ticket["ticket_id"], reply_text)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.success(
                        "Reply #{} recorded locally. It was not sent to the customer.".format(
                            reply_id
                        )
                    )

st.subheader("Customer orders")
if order_results.empty:
    st.warning("No orders found.")
else:
    display = order_results.copy()
    display["created_at"] = display["created_at"].astype(str)
    display["flag"] = display.apply(
        lambda row: (
            "Shipped over 7 days"
            if shipped_over_7_days(row.to_dict())
            else ""
        ),
        axis=1,
    )
    st.dataframe(
        display[
            [
                "order_id",
                "customer_name",
                "customer_phone",
                "status",
                "courier",
                "awb",
                "created_at",
                "items",
                "total",
                "flag",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )
