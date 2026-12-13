import sqlite3
from datetime import datetime

import pandas as pd
import streamlit as st

from support_tool import (
    DB_PATH,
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

query = st.text_input(
    "Search by phone number, order ID, or AWB",
    placeholder="9876500011",
)

order_results = search_orders(orders, query)

st.subheader("Open tickets")
open_tickets = tickets[tickets["status"].str.lower() == "open"].copy()
counts = open_ticket_counts(open_tickets.to_dict("records"))

if open_tickets.empty:
    st.info("No open tickets.")
else:
    for ticket in open_tickets.to_dict("records"):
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
            f"{ticket['channel']} · **{flag_text}**"
        )
        st.caption(latest_text)
        st.text_area(
            "Suggested reply",
            value=suggested_reply(latest),
            height=90,
            key="reply_" + ticket["ticket_id"],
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
