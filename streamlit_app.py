import sqlite3
from html import escape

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
    :root {
        --brew-green: #174b37;
        --brew-ink: #20362a;
        --brew-muted: #68796e;
        --brew-cream: #f6f3e9;
        --brew-border: #dfdfd1;
    }
    .stApp, [data-testid="stAppViewContainer"] {
        background: var(--brew-cream);
        color: var(--brew-ink);
    }
    .stAppHeader { background: transparent; }
    h1, h2, h3, p, label, [data-testid="stMetricLabel"] {
        color: var(--brew-ink) !important;
    }
    h1 { letter-spacing: -0.04em; font-weight: 700; }
    h2, h3 { letter-spacing: -0.02em; }
    [data-testid="stCaptionContainer"], .stCaption {
        color: var(--brew-muted) !important;
    }
    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div,
    [data-baseweb="select"] > div {
        background: #fffefa !important;
        border: 1px solid var(--brew-border) !important;
        border-radius: 12px !important;
        color: var(--brew-ink) !important;
    }
    input, textarea, [data-baseweb="select"] *, [data-baseweb="input"] * {
        color: var(--brew-ink) !important;
        -webkit-text-fill-color: var(--brew-ink) !important;
    }
    input::placeholder, textarea::placeholder {
        color: #849087 !important;
        -webkit-text-fill-color: #849087 !important;
    }
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stButton"] button {
        background: var(--brew-green) !important;
        color: #fff !important;
        -webkit-text-fill-color: #fff !important;
        border: 1px solid var(--brew-green) !important;
        border-radius: 999px !important;
        font-weight: 650 !important;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    [data-testid="stFormSubmitButton"] button *,
    [data-testid="stButton"] button * {
        color: #fff !important;
        -webkit-text-fill-color: #fff !important;
    }
    [data-testid="stFormSubmitButton"] button:hover,
    [data-testid="stButton"] button:hover {
        background: #24654b !important;
        border-color: #24654b !important;
        color: white !important;
        transform: translateY(-1px);
        box-shadow: 0 5px 14px #174b3728;
    }
    [data-testid="stMetric"] {
        background: #fffefa;
        border: 1px solid var(--brew-border);
        border-radius: 16px;
        padding: 14px 18px;
        box-shadow: 0 4px 14px #253c2d0b;
    }
    [data-testid="stMetricValue"] { color: var(--brew-green) !important; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #fffefa;
        border-color: var(--brew-border) !important;
        border-radius: 16px !important;
        box-shadow: 0 4px 14px #253c2d0b;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stExpander"]) {
        border-left: 4px solid #71934f !important;
        margin: 10px 0;
        transition: box-shadow .18s ease, transform .18s ease;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:has([data-testid="stExpander"]):hover {
        box-shadow: 0 9px 24px #253c2d16;
        transform: translateY(-1px);
    }
    [data-testid="stExpander"] {
        border: 1px solid #e8e5d9 !important;
        border-radius: 11px !important;
        background: #faf9f3 !important;
    }
    [data-testid="stExpander"] summary:hover {
        color: var(--brew-green) !important;
    }
    .ticket-heading {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 9px;
        margin: 2px 0 10px;
    }
    .ticket-number {
        color: var(--brew-green);
        font-weight: 750;
        font: 750 18px/1.2 Arial, sans-serif;
        letter-spacing: .01em;
    }
    .ticket-chip {
        display: inline-block;
        border-radius: 999px;
        padding: 4px 9px;
        font: 600 11px/1.2 Arial, sans-serif;
        letter-spacing: .04em;
        text-transform: uppercase;
    }
    .channel-chip {
        color: #53665a;
        background: #edf0e7;
    }
    .status-open {
        color: #15583b;
        background: #e0f0df;
    }
    .status-closed {
        color: #59645d;
        background: #eceee9;
    }
    .ticket-subline {
        color: var(--brew-muted);
        font: 13px/1.5 Arial, sans-serif;
        margin: 0 0 11px;
    }
    .ticket-message {
        background: #f7f7ef;
        border: 1px solid #e8e9dc;
        border-left: 3px solid #a6b887;
        border-radius: 0 12px 12px 0;
        color: #263c2d;
        padding: 12px 14px;
        margin: 8px 0 12px;
        font: 14px/1.55 Arial, sans-serif;
        overflow-wrap: anywhere;
    }
    .message-label, .order-label {
        color: #778477;
        display: block;
        font: 700 10px/1.3 Arial, sans-serif;
        letter-spacing: .1em;
        margin-bottom: 5px;
        text-transform: uppercase;
    }
    .ticket-order {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 8px 16px;
        border-top: 1px solid #eeede4;
        padding-top: 10px;
        color: #617267;
        font: 12px/1.4 Arial, sans-serif;
    }
    .ticket-order strong { color: #294d38; }
    .priority-chip {
        color: #783d20;
        background: #f8e6d5;
        border: 1px solid #efd4bb;
    }
    .priority-chip.high {
        color: #7e2e25;
        background: #fbe2dc;
        border-color: #efc5bb;
    }
    .ticket-flags {
        color: #8a4823;
        background: #f8e9d8;
        border-radius: 9px;
        padding: 8px 10px;
        margin: 8px 0 10px;
        font: 600 12px/1.4 Arial, sans-serif;
    }
    [data-testid="stExpander"] summary {
        font-weight: 650;
    }
    [data-testid="stTabs"] button[role="tab"] {
        color: var(--brew-muted) !important;
        font-weight: 650;
    }
    [data-testid="stTabs"] button[aria-selected="true"] {
        color: var(--brew-green) !important;
        border-bottom-color: var(--brew-green) !important;
    }
    [data-baseweb="tab-highlight"] {
        background-color: var(--brew-green) !important;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid var(--brew-border);
        border-radius: 14px;
        background: #fffefa;
    }
    .announcement {
        background: var(--brew-green); color: white; text-align: center;
        padding: 9px 16px; border-radius: 999px; margin-bottom: 12px;
        font-size: 13px; letter-spacing: .02em;
    }
    .page-subtitle { color: var(--brew-muted); margin-top: -12px; }
    @media (max-width: 700px) {
        .block-container { padding: 1.1rem 1rem 2rem; }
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
    '<div class="announcement">DAILY BREW &nbsp; · &nbsp; SUPPORT OPERATIONS</div>',
    unsafe_allow_html=True,
)
st.title("Support workspace")
st.markdown(
    '<p class="page-subtitle">A clear view of customer orders, open conversations, and delivery follow-ups.</p>',
    unsafe_allow_html=True,
)

with st.form("support_search"):
    st.text_input(
        "Search orders and tickets",
        placeholder="Phone, order ID, AWB, ticket ID, or ticket text",
        key="support_search_query",
    )
    st.form_submit_button("Search", type="primary")

query = st.session_state.get("support_search_query", "")

order_results = search_orders(orders, query)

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

orders_by_phone = {}
ordered = orders.assign(_created=pd.to_datetime(orders["created_at"])).sort_values(
    "_created", ascending=False
)
for row in ordered.drop_duplicates("customer_phone").to_dict("records"):
    orders_by_phone[str(row["customer_phone"])] = row

overdue_count = sum(
    shipped_over_7_days(row)
    for row in orders.to_dict("records")
)
multiple_ticket_customers = sum(
    count > 1 for count in counts.values()
)
metric_cols = st.columns(3)
metric_cols[0].metric(
    "Open tickets",
    sum(ticket["status"].lower() == "open" for ticket in all_ticket_rows),
)
metric_cols[1].metric("Overdue shipments", overdue_count)
metric_cols[2].metric("Customers with repeat tickets", multiple_ticket_customers)

inbox_tab, orders_tab = st.tabs(["Ticket inbox", "Orders"])
with inbox_tab:
    st.subheader("Ticket inbox")
    control_cols = st.columns([1, 1, 2])
    status_filter = control_cols[0].selectbox(
        "Ticket status", ["Open tickets", "All statuses"]
    )
    flagged_only = control_cols[1].checkbox("Flagged only")
    control_cols[2].caption(
        "Search by ticket ID, message, phone, order ID, or AWB."
    )

    if status_filter == "Open tickets":
        ticket_results = [
            ticket for ticket in ticket_results
            if ticket["status"].lower() == "open"
        ]
    if flagged_only:
        ticket_results = [
            ticket for ticket in ticket_results
            if counts.get(ticket["customer_phone"], 0) > 1
            or shipped_over_7_days(
                orders_by_phone.get(str(ticket["customer_phone"]))
            )
        ]

    if not ticket_results:
        st.info("No tickets match these filters. Try a different search or status.")
    else:
        st.caption("{} matching ticket(s)".format(len(ticket_results)))
        page_size = 25
        page_count = (len(ticket_results) + page_size - 1) // page_size
        page = st.selectbox("Ticket page", range(1, page_count + 1))
        start = (page - 1) * page_size
        for ticket in ticket_results[start:start + page_size]:
            phone = ticket["customer_phone"]
            latest = orders_by_phone.get(str(phone))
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

            with st.container(border=True):
                is_flagged = bool(flags)
                status_class = (
                    "open" if ticket["status"].lower() == "open" else "closed"
                )
                st.markdown(
                    '<div class="ticket-heading">'
                    '<span class="ticket-number">{}</span>'
                    '<span class="ticket-chip channel-chip">{}</span>'
                    '<span class="ticket-chip status-{}">{}</span>'
                    '<span class="ticket-chip priority-chip {}">{}</span>'
                    '</div>'.format(
                        escape(str(ticket["ticket_id"])),
                        escape(str(ticket["channel"]).title()),
                        status_class,
                        escape(str(ticket["status"].title())),
                        "high" if "Shipped over 7 days" in flags else "",
                        "Needs attention" if is_flagged else "Routine",
                    ),
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div class="ticket-subline">Customer phone: {}</div>'.format(
                        escape(str(phone))
                    ),
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div class="ticket-message"><span class="message-label">'
                    'Customer message</span>{}</div>'.format(
                        escape(str(ticket["message"] or "No message provided"))
                    ),
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div class="ticket-order">'
                    '<span><span class="order-label">Latest order</span>'
                    '<strong>{}</strong> · {}</span>'
                    '<span>{}</span></div>'.format(
                        escape(str(latest["order_id"])) if latest else "No linked order",
                        escape(str(latest["status"]).title()) if latest else "—",
                        escape(str(latest["created_at"])) if latest else "",
                    ),
                    unsafe_allow_html=True,
                )
                if flags:
                    st.markdown(
                        '<div class="ticket-flags">⚑ {}</div>'.format(
                            escape(flag_text)
                        ),
                        unsafe_allow_html=True,
                    )
                with st.expander("Reply actions and order details"):
                    st.caption(latest_text)
                    previous_reply = latest_logged_reply(ticket["ticket_id"])
                    if previous_reply:
                        st.info("Last logged reply: {}".format(previous_reply[0]))
                    if ticket["status"].lower() == "open":
                        with st.form("reply_form_" + ticket["ticket_id"]):
                            reply_text = st.text_area(
                                "Suggested reply · edit before logging",
                                value=suggested_reply(latest),
                                height=90,
                                key="reply_" + ticket["ticket_id"],
                            )
                            submitted = st.form_submit_button(
                                "Log reply locally",
                                type="primary",
                            )
                        if submitted:
                            try:
                                reply_id = log_reply(ticket["ticket_id"], reply_text)
                            except ValueError as exc:
                                st.error(str(exc))
                            else:
                                st.success(
                                    "Reply #{} saved. It was not sent externally.".format(
                                        reply_id
                                    )
                                )

with orders_tab:
    st.subheader("Customer orders")
    if order_results.empty:
        st.info("Search by phone, order ID, or AWB to find customer orders.")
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
