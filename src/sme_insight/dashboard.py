"""Single-session analyst workspace. Uploaded content is never persisted."""

from pathlib import Path

import pandas as pd
import streamlit as st

from .analysis import ValidationError, analyze, parse_csv, source_hash
from .presentation import balance_points, flow_buckets, ledger_rows
from .reporting import html_report, json_report, review_bundle, table_csv

ROOT = Path(__file__).resolve().parents[2]
PAGES = ["Overview", "Cash flows", "Counterparties & categories", "Accounts & transactions",
         "Data quality", "Review & export"]
NOTE_KEYS = ("reviewer", "review_notes", "follow_up")
FLOW_COLORS = {"domain": ["External inflows", "External outflows"], "range": ["#2563EB", "#C65D17"]}


def reset_context(context):
    """Clear context-specific state before any of its widgets are instantiated."""
    if st.session_state.get("review_context") != context:
        for key in list(st.session_state):
            if key in NOTE_KEYS or key.startswith(("view_", "ledger_", "note_widget_")):
                del st.session_state[key]
        st.session_state["review_context"] = context


def save_note(name):
    st.session_state[name] = st.session_state["note_widget_" + name]


def reset_ledger():
    for key in list(st.session_state):
        if key.startswith("ledger_"):
            del st.session_state[key]


def table(records):
    st.dataframe(pd.DataFrame(records), hide_index=True, width="stretch")


def flow_chart(records, currency):
    st.vega_lite_chart(pd.DataFrame(records), {
        "height": 290, "mark": {"type": "bar", "cornerRadiusTopLeft": 2, "cornerRadiusTopRight": 2},
        "encoding": {
            "x": {"field": "period", "type": "ordinal", "title": "Calendar period start", "axis": {"labelAngle": -35, "labelOverlap": True}},
            "xOffset": {"field": "flow"},
            "y": {"field": "amount", "type": "quantitative", "title": currency},
            "color": {"field": "flow", "type": "nominal", "scale": FLOW_COLORS, "legend": {"title": None, "orient": "top"}},
            "tooltip": [{"field": "period", "title": "Period start"}, {"field": "period_end", "title": "Period end"},
                        {"field": "flow"}, {"field": "amount", "type": "quantitative", "format": ",.2f"},
                        {"field": "currency"}, {"field": "partial_period", "title": "Partial observed period"}]
        }}, width="stretch")
    st.caption("Calendar totals exclude explicitly tagged internal transfers. First and last periods may be partial. Zero recorded flow does not verify inactivity or statement completeness. Weeks start Monday.")


def overview(result, rows):
    summary, coverage, currency = result["summary"], result["coverage"], result["currency"]
    for col, label, value in zip(st.columns(4),
            ["External inflows", "External outflows", "Net external flow", "Days with transactions"],
            [f"{summary['external_inflows']:,.2f}", f"{summary['external_outflows']:,.2f}",
             f"{summary['net_external_flow']:,.2f}", f"{coverage['days_with_transactions']} / {coverage['observed_calendar_days']}"]):
        with col:
            with st.container(border=True, key="card_metric_" + label.replace(" ", "_")):
                st.metric(label, value)
    st.caption(f"Amounts in {currency} for the observed period above. Inflows minus outflows = net external flow; this is not profit or repayment capacity.")
    with st.container(border=True, key="card_flow"):
        st.subheader("Recorded cash flows")
        flow_chart(flow_buckets(rows, result["business_id"]), currency)
    st.subheader("Evidence to review")
    for index, item in enumerate(result["observations"]):
        with st.container(border=True, key=f"card_observation_{index}"):
            st.markdown("**" + item["topic"] + "**")
            st.write(item["evidence"])
            with st.expander("Question for professional review"):
                st.write(item["question"])
    st.caption("Calculations and review questions are separate from your professional notes.")


def cash_flows(result, rows):
    st.subheader("External flow timeline")
    frequency = st.radio("Chart interval", ["Daily", "Weekly", "Monthly"], index=2, horizontal=True, key="view_frequency")
    flow_chart(flow_buckets(rows, result["business_id"], frequency), result["currency"])
    st.subheader("Two 30-day windows")
    comparison = result["comparison"]
    left, right = st.columns(2)
    with left:
        with st.container(border=True, key="card_current"):
            st.metric("Current external inflows", f"{comparison['current_inflows']:,.2f} {result['currency']}")
            st.caption(f"{comparison['current_start']} to {comparison['current_end']} (inclusive)")
    with right:
        with st.container(border=True, key="card_previous"):
            st.metric("Previous external inflows", f"{comparison['previous_inflows']:,.2f} {result['currency']}")
            st.caption(f"{comparison['previous_start']} to {comparison['previous_end']} (inclusive)")
    change = comparison["inflow_change_pct"]
    if change is None:
        st.info("Percentage change unavailable: fewer than 60 observed calendar days or zero previous-window inflows. Window totals reflect supplied records only.")
    else:
        st.write(f"Recorded inflow change: {change:+.2f}%")
    with st.expander("Calculation and monthly evidence"):
        st.write("Change = (current inflows − previous inflows) / previous inflows × 100. Both windows contain 30 calendar days, anchored to the last supplied transaction. An observed span does not establish statement completeness.")
        table(result["monthly"])
    st.subheader("Largest external transactions")
    st.caption("Up to five per direction across the observed period, internal transfers excluded. Share = transaction amount / external total for its direction × 100.")
    if result["largest_transactions"]:
        table(result["largest_transactions"])
    else:
        st.info("No positive external transactions were supplied.")


def ranked_chart(records, name, amount, currency, *, percentage=False):
    st.vega_lite_chart(pd.DataFrame(records), {
        "height": {"step": 29}, "mark": {"type": "bar", "color": "#0F766E"},
        "encoding": {
            "y": {"field": name, "type": "nominal", "sort": "-x", "title": None},
            "x": {"field": amount, "type": "quantitative", "title": currency},
            "tooltip": [{"field": name}, {"field": amount, "type": "quantitative", "format": ",.2f"}] +
                       ([{"field": "share_of_known_inflows_pct", "title": "Share of identified inflows (%)", "format": ".2f"}] if percentage else [])
        }}, width="stretch")


def counterparties(result, rows):
    st.subheader("Identified incoming counterparties")
    known = result["summary"]["identified_inflow_coverage_pct"]
    st.write("Identified-inflow coverage: " + (f"{known:.2f}% of all external inflows" if known is not None else "Unavailable — zero external inflows"))
    st.caption("Ranking shares = counterparty inflows / identified positive external inflows × 100, across the observed period above. Unknown counterparties are excluded from this denominator.")
    if result["counterparties"]:
        limit = st.radio("Counterparties shown", ["Top 10", "All"], horizontal=True, key="view_parties")
        display = result["counterparties"][:10] if limit == "Top 10" else result["counterparties"]
        ranked_chart(display, "counterparty_id", "inflows", result["currency"], percentage=True)
        with st.expander("Counterparty evidence table"):
            table(result["counterparties"])
    else:
        st.info("No identified positive external inflows were supplied.")
    st.subheader("Repeated outflow counterparties")
    st.caption(f"Identified payees with positive external outflows in two or more of {len(result['monthly'])} observed calendar months; first and last months may be partial. Share = payee total / all external outflows × 100. Repetition in supplied records does not establish a fixed obligation.")
    if result["repeated_outflow_counterparties"]:
        table(result["repeated_outflow_counterparties"])
    else:
        st.info("No identified payee received external outflows in more than one calendar month.")
    st.subheader("Supplied transaction categories")
    st.caption("Amounts and counts cover the observed period above and include internal transfers. Categories are supplied annotations, not independently verified business classifications.")
    for field, label, color in (("inflows", "Recorded inflows", "#2563EB"), ("outflows", "Recorded outflows", "#C65D17")):
        st.vega_lite_chart(pd.DataFrame(result["categories"]), {
            "height": {"step": 29}, "mark": {"type": "bar", "color": color},
            "encoding": {"y": {"field": "category", "type": "nominal", "title": None, "sort": "-x"},
                         "x": {"field": field, "type": "quantitative", "title": f"{label} ({result['currency']})"},
                         "tooltip": [{"field": "category"}, {"field": field, "format": ",.2f", "type": "quantitative"}, {"field": "transactions", "title": "Category transaction count"}]}}, width="stretch")
    with st.expander("Category amounts and transaction counts"):
        table(result["categories"])


def accounts(result, rows):
    st.subheader("Account balance observations")
    account_ids = sorted({row.account_id for row in rows})
    account = st.selectbox("Balance account", account_ids, key="view_balance_account")
    points = balance_points(rows, result["business_id"], account)
    observed = [point for point in points if point["balance"] is not None]
    st.caption(f"{len(observed)} of {len(points)} transaction records have balances for this account. Points are supplied post-transaction observations, not daily minima or a combined balance. Missing balances are not filled; tied timestamps retain separate observations.")
    if observed:
        st.vega_lite_chart(pd.DataFrame(observed), {
            "height": 240, "mark": {"type": "point", "filled": True, "color": "#0F766E", "opacity": 0.65},
            "encoding": {"x": {"field": "timestamp", "type": "temporal", "title": "Supplied local timestamp"},
                         "y": {"field": "balance", "type": "quantitative", "title": result["currency"], "scale": {"zero": False}},
                         "tooltip": [{"field": "timestamp"}, {"field": "transaction_id"}, {"field": "balance", "format": ",.2f", "type": "quantitative"}, {"field": "currency"}]}}, width="stretch")
    else:
        st.info("No balance observations were supplied for this account.")
    with st.expander("Account balance evidence and missing observations"):
        table([item for item in result["account_balances"] if item["account_id"] == account])
        table(points)
    st.divider()
    st.subheader("Transaction explorer")
    st.caption("These filters affect only the ledger. Overview calculations and exports always cover the full selected business. Search matches IDs and category labels literally.")
    st.button("Reset ledger filters", on_click=reset_ledger)
    columns = st.columns(3)
    all_option = "All"
    selected_account = columns[0].selectbox("Ledger account", [None] + account_ids, format_func=lambda value: all_option if value is None else value, key="ledger_account")
    direction = columns[1].selectbox("Direction", [None, "in", "out"], format_func=lambda value: all_option if value is None else value, key="ledger_direction")
    category = columns[2].selectbox("Category", [None] + sorted({row.category for row in rows}), format_func=lambda value: all_option if value is None else value, key="ledger_category")
    first = min(row.timestamp.date() for row in rows)
    last = max(row.timestamp.date() for row in rows)
    columns = st.columns(2)
    dates = columns[0].date_input("Ledger dates (inclusive)", value=(first, last), min_value=first, max_value=last, key="ledger_dates")
    party = columns[1].selectbox("Counterparty", [None] + sorted({row.counterparty_id for row in rows}),
                               format_func=lambda value: "All" if value is None else value or "Unknown", key="ledger_party")
    search = st.text_input("Search transactions", placeholder="Transaction, account or counterparty ID", key="ledger_search")
    if len(dates) != 2:
        st.info("Select both a start and an end date to show matching records.")
        return
    records = ledger_rows(rows, result["business_id"], account=selected_account, start=dates[0], end=dates[1], direction=direction,
                          category=category, counterparty=party, search=search)
    st.write(f"{len(records):,} matching records / {len(rows):,} supplied records")
    if records:
        table(records)
    else:
        st.info("No supplied transactions match these filters. Reset the filters to see the full ledger.")


def quality(result, rows):
    summary = result["summary"]
    count = summary["transactions"]
    known = summary["identified_inflow_coverage_pct"]
    cards = [("Balances supplied", f"{count - summary['missing_balance_transactions']} / {count} records"),
             ("Unclassified transactions", f"{summary['unclassified_transactions']} / {count} records"),
             ("Identified-inflow coverage", f"{known:.2f}%" if known is not None else "Unavailable"),
             ("Two 30-day windows", "Span available" if result["comparison"]["span_covers_both_windows"] else "Insufficient span")]
    for index, (label, value) in enumerate(cards):
        if index % 2 == 0:
            columns = st.columns(2)
        with columns[index % 2]:
            with st.container(border=True, key=f"card_quality_{index}"):
                st.markdown("**" + label + "**")
                st.write(value)
    st.caption("All measures cover the observed period above. Identified-inflow coverage = identified external inflows / all external inflows × 100; unavailable when the denominator is zero. A 60-day span does not verify completeness.")
    st.subheader("Runs without supplied transactions")
    st.caption("Longest runs of calendar days inside the observed period with no supplied records, longest first. A run can reflect inactivity, a partial export or activity in accounts not supplied.")
    if result["coverage_gaps"]:
        table(result["coverage_gaps"])
    else:
        st.info("Every calendar day in the observed period has at least one supplied transaction.")
    st.subheader("Evidence limitations")
    for limitation in result["limitations"]:
        st.info(limitation)
    with st.expander("Advanced provenance and calculation details"):
        st.json({"coverage": result["coverage"], "comparison_windows": result["comparison"],
                 "source_sha256": result["source_sha256"], "analysis_version": result["analysis_version"]})
        st.caption("The fingerprint identifies uploaded bytes; it does not authenticate statements or verify completeness.")


def review(result, rows):
    st.subheader("Professional working notes")
    st.write("Record your interpretation and the evidence still needed. Lending decisions belong in your institution's review process.")
    for name, label in zip(NOTE_KEYS, ["Reviewer name or reference (self-entered)", "Professional observations", "Follow-up evidence requested"]):
        widget_key = "note_widget_" + name
        st.session_state[widget_key] = st.session_state.get(name, "")
        renderer = st.text_input if name == "reviewer" else st.text_area
        renderer(label, key=widget_key, max_chars=200 if name == "reviewer" else 10000, on_change=save_note, args=(name,))
    st.caption("Notes remain in this session until exported. Changing the file or business clears them. Reviewer identity is self-entered; authenticated sign-off is not implemented.")
    bundle = review_bundle(result, *(st.session_state.get(name, "") for name in NOTE_KEYS))
    with st.expander("Evidence brief preview"):
        st.write(f"Business: {result['business_id']} · {result['currency']}")
        table([{"metric": key, "value": str(value)} for key, value in result["summary"].items()])
        st.markdown("**Calculated evidence**")
        for item in result["observations"]:
            st.write(item["evidence"])
            st.caption("Review question: " + item["question"])
        st.markdown("**Limitations**")
        for limitation in result["limitations"]:
            st.write(limitation)
        st.markdown("**Professional notes (user-entered)**")
        st.text(st.session_state.get("review_notes", "") or "No observations entered.")
        st.markdown("**Follow-up evidence requested (user-entered)**")
        st.text(st.session_state.get("follow_up", "") or "No follow-up entered.")
    columns = st.columns(3)
    columns[0].download_button("Download evidence report", html_report(bundle), "transaction_evidence.html", "text/html", width="stretch")
    columns[1].download_button("Download analysis JSON", json_report(bundle), "transaction_evidence.json", "application/json", width="stretch")
    columns[2].download_button("Download monthly CSV", table_csv(result["monthly"]), "monthly_flows.csv", "text/csv", width="stretch")
    st.caption("The standalone HTML report can be printed to PDF in your browser. Downloads cover the full selected business and may contain sensitive information.")


def main():
    st.set_page_config(page_title="SME Credit", page_icon="📊", layout="wide", initial_sidebar_state="expanded")
    st.markdown("""<style>
    [data-testid="stMetricValue"] {font-size:clamp(1rem, 1.7vw, 1.8rem);overflow-wrap:anywhere;}
    [data-testid="stMetricValue"] > div {white-space:normal;}
    [class*="st-key-card_"] {background:#FFFFFF;border-radius:12px;}
    .block-container {padding-top:2rem;}
    h1 {letter-spacing:-0.035em;} h2,h3 {letter-spacing:-0.02em;}
    </style>""", unsafe_allow_html=True)
    with st.sidebar:
        st.title("SME Credit")
        st.caption("Transaction evidence. Professional judgment.")
        business_slot = st.empty()
        page = st.radio("Workspace", PAGES, key="navigation")
        st.divider()
        source = st.radio("Choose data", ["Fabricated demonstration", "Upload transaction CSV"], key="source")
        with st.expander("Input guidance & template"):
            st.write("Supply the documented UTF-8 CSV: non-negative amounts, explicit in/out direction, one currency per business. Optional categories and balances remain supplied annotations.")
            st.download_button("Download CSV template", (ROOT / "sample_data" / "upload_template.csv").read_bytes(), file_name="transaction_template.csv", mime="text/csv")
            st.caption("See docs/INPUT_SCHEMA.md for the complete field contract.")
        content = None
        if source == "Fabricated demonstration":
            content = (ROOT / "sample_data" / "fabricated_transactions.csv").read_bytes()
        else:
            upload = st.file_uploader("Transaction CSV", type=["csv"])
            if upload is not None:
                content = upload.getvalue()
        st.caption("Local session only. Uploads and notes remain in memory; deliberate downloads create local exports.")
    if content is None:
        reset_context(None)
        st.title("Start an evidence review")
        st.info("Upload a transaction CSV in the sidebar, or choose the fabricated demonstration.")
        return
    try:
        rows = parse_csv(content)
    except ValidationError as exc:
        reset_context(None)
        st.error(str(exc))
        st.info("Correct the source file and upload again. No rows were silently dropped.")
        return
    fingerprint = source_hash(content)
    business = business_slot.selectbox("Business under review", sorted({row.business_id for row in rows}), key="business")
    reset_context((fingerprint, business))
    selected = [row for row in rows if row.business_id == business]
    result = analyze(selected, business, fingerprint)
    coverage, summary = result["coverage"], result["summary"]
    st.title(page)
    with st.container(border=True, key="card_header"):
        st.text(business)
        st.caption(f"{coverage['first_transaction']} → {coverage['last_transaction']} · {result['currency']} · {summary['transactions']:,} transactions · {summary['accounts']} account(s)")
        if source == "Fabricated demonstration":
            st.caption("FABRICATED DEMONSTRATION · Every business, account and transaction is invented.")
    st.caption("Observed period = first-to-last supplied transaction; completeness is unverified. Descriptive evidence for professional review.")
    dict(zip(PAGES, [overview, cash_flows, counterparties, accounts, quality, review]))[page](result, selected)


if __name__ == "__main__":
    main()
