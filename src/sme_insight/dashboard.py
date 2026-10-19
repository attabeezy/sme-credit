"""Single-session evidence workspace. Uploaded content is not persisted."""

from pathlib import Path

import pandas as pd
import streamlit as st

from .analysis import ValidationError, analyze, parse_csv, source_hash
from .reporting import html_report, json_report, review_bundle, table_csv

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    st.set_page_config(page_title="SME Credit Insight", page_icon="📊", layout="wide")
    st.title("SME Credit Insight")
    st.markdown("### Transaction evidence. Professional judgment.")
    st.write("Explore recorded cash flows and prepare an evidence brief for SME or micro-credit review.")
    st.caption("Descriptive analytics only. The application does not produce a credit score, approval, loan limit, or default probability.")
    with st.sidebar:
        st.header("Evidence source")
        source = st.radio("Choose data", ["Fabricated demonstration", "Upload transaction CSV"])
        if source == "Fabricated demonstration":
            content = (ROOT / "sample_data" / "fabricated_transactions.csv").read_bytes()
            st.info("Every business, account, and transaction in this sample is fabricated.")
        else:
            st.caption("Use the documented template. Amounts are non-negative; direction is in/out. One currency per business.")
            upload = st.file_uploader("Transaction CSV", type=["csv"])
            st.download_button("Download CSV template", (ROOT / "sample_data" / "upload_template.csv").read_bytes(),
                               file_name="transaction_template.csv", mime="text/csv")
            if upload is None:
                st.info("Upload a file to begin. See docs/INPUT_SCHEMA.md for the field contract.")
                return
            content = upload.getvalue()
        st.caption("Local prototype: uploaded bytes remain in process/session memory; the app does not write them to disk. Clear the upload or close the session when finished.")
    try:
        rows = parse_csv(content)
    except ValidationError as exc:
        st.error(str(exc))
        st.info("Correct the source file and upload again. No rows were silently dropped.")
        return
    fingerprint = source_hash(content)
    businesses = sorted({row.business_id for row in rows})
    business = st.selectbox("Business under review", businesses)
    # Reset annotations when either the file or reviewed business changes.
    context = (fingerprint, business)
    if st.session_state.get("review_context") != context:
        for key in ("reviewer", "review_notes", "follow_up"):
            st.session_state.pop(key, None)
        st.session_state["review_context"] = context
    result = analyze(rows, business, fingerprint)
    summary, coverage, currency = result["summary"], result["coverage"], result["currency"]
    st.caption(f"{coverage['first_transaction']} → {coverage['last_transaction']} · "
               f"{summary['transactions']:,} transactions · {summary['accounts']} accounts · {currency}")
    columns = st.columns(4)
    columns[0].metric("Recorded external inflows", f"{summary['external_inflows']:,.2f} {currency}")
    columns[1].metric("Recorded external outflows", f"{summary['external_outflows']:,.2f} {currency}")
    columns[2].metric("Net external flow", f"{summary['net_external_flow']:,.2f} {currency}")
    columns[3].metric("Days with transactions", f"{coverage['days_with_transactions']} / {coverage['observed_calendar_days']}")
    st.caption("External flows exclude only explicitly tagged internal transfers. Inflow is not verified sales; net flow is not profit or repayment capacity.")
    overview, activity, quality, review = st.tabs(["Cash-flow evidence", "Patterns & accounts", "Data quality", "Professional review & export"])
    with overview:
        st.subheader("Monthly recorded external flows")
        monthly = pd.DataFrame(result["monthly"])
        st.bar_chart(monthly.set_index("month")[["external_inflows", "external_outflows"]], stack=False)
        st.dataframe(monthly, hide_index=True, width="stretch")
        st.caption("First and last months may be partial. Months with no supplied transactions show zero recorded flow; statement completeness is unverified.")
        st.subheader("Evidence and questions")
        for item in result["observations"]:
            with st.container(border=True):
                st.markdown(f"**{item['topic']}**")
                st.write(item["evidence"])
                st.caption("For the professional: " + item["question"])
    with activity:
        st.subheader("Supplied transaction categories")
        st.dataframe(pd.DataFrame(result["categories"]), hide_index=True, width="stretch")
        st.subheader("Inflow counterparties")
        st.caption("Shares use identified external inflows only. Unknown counterparties are excluded from this denominator.")
        if result["counterparties"]:
            st.dataframe(pd.DataFrame(result["counterparties"][:20]), hide_index=True, width="stretch")
        else:
            st.info("No identified positive external inflows available.")
        st.subheader("Account balance observations")
        st.caption("Balances are transaction-time observations, not daily minimums or a combined balance. Latest observations may be stale.")
        if result["account_balances"]:
            st.dataframe(pd.DataFrame(result["account_balances"]), hide_index=True, width="stretch")
        else:
            st.info("Balances were not supplied.")
    with quality:
        st.subheader("What the file supports")
        for limitation in result["limitations"]:
            st.write("• " + limitation)
        st.json({"coverage": coverage, "comparison_windows": result["comparison"],
                 "source_sha256": fingerprint, "analysis_version": result["analysis_version"]})
        st.caption("A file hash identifies the supplied bytes. It does not authenticate the source or verify that statements are genuine.")
    with review:
        st.subheader("Professional working notes")
        st.write("Record interpretation and evidence still needed. Final lending decisions belong in the institution's review process.")
        reviewer = st.text_input("Reviewer name or reference (self-entered)", key="reviewer", max_chars=200)
        notes = st.text_area("Professional observations", key="review_notes", max_chars=10000)
        follow_up = st.text_area("Follow-up evidence requested", key="follow_up", max_chars=10000)
        st.caption("Notes remain in this session until exported. Changing the file or business clears them. No authenticated sign-off or persistent audit trail is implemented.")
        bundle = review_bundle(result, reviewer, notes, follow_up)
        left, middle, right = st.columns(3)
        left.download_button("Download evidence report", html_report(bundle), "transaction_evidence.html", "text/html")
        middle.download_button("Download analysis JSON", json_report(bundle), "transaction_evidence.json", "application/json")
        right.download_button("Download monthly CSV", table_csv(result["monthly"]), "monthly_flows.csv", "text/csv")
        st.caption("The HTML report opens independently and can be printed to PDF in a browser. Downloads include sensitive business information; handle them under your organization's data policy.")


if __name__ == "__main__":
    main()
