"""Dashboard navigation, evidence exploration and context isolation checks."""

import importlib.util
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

from test_analysis import data, row
from sme_insight.analysis import parse_csv, analyze
from sme_insight.presentation import flow_buckets, ledger_rows, balance_points


class PresentationTests(unittest.TestCase):
    def test_calendar_buckets_decimal_transfer_and_business_isolation(self):
        rows = parse_csv(data(row(timestamp="2026-01-31", amount="0.10"),
                              row(transaction_id="T2", timestamp="2026-02-01", amount="0.20"),
                              row(transaction_id="T3", timestamp="2026-02-02", amount="999", category="internal_transfer"),
                              row(transaction_id="T4", timestamp="2026-02-02", direction="out", amount="0.05", category="supplier_payment"),
                              row(business_id="OTHER", amount="999")))
        for frequency in ("Daily", "Weekly", "Monthly"):
            buckets = flow_buckets(rows, "SHOP", frequency)
            self.assertAlmostEqual(sum(item["amount"] for item in buckets if item["flow"] == "External inflows"), 0.3)
            self.assertEqual(sum(item["amount"] for item in buckets if item["flow"] == "External outflows"), 0.05)
        weeks = flow_buckets(rows, "SHOP", "Weekly")
        self.assertEqual([item["period"] for item in weeks[::2]], ["2026-01-26", "2026-02-02"])
        self.assertEqual(weeks[0]["amount"], 0.3)
        months = flow_buckets(rows, "SHOP", "Monthly")
        self.assertEqual([item["amount"] for item in months], [0.1, 0.0, 0.2, 0.05])
        self.assertTrue(months[0]["partial_period"])

    def test_missing_buckets_ledger_filters_and_tied_balances(self):
        rows = parse_csv(data(row(balance_after=""), row(transaction_id="T2", balance_after="80"),
                              row(transaction_id="T3", timestamp="2026-03-01", balance_after="90", counterparty_id=""),
                              row(business_id="OTHER", amount="999")))
        self.assertEqual(flow_buckets(rows, "SHOP")[2]["amount"], 0)
        records = ledger_rows(rows, "SHOP", account="A1", direction="in", category="customer_receipt", search="t2")
        self.assertEqual([item["transaction_id"] for item in records], ["T2"])
        self.assertEqual(len(ledger_rows(rows, "SHOP", counterparty="")), 1)
        self.assertEqual(len(ledger_rows(rows, "SHOP", start=date(2026, 3, 1), end=date(2026, 3, 1))), 1)
        self.assertEqual(ledger_rows(rows, "SHOP", search="absent"), [])
        points = balance_points(rows, "SHOP", "A1")
        self.assertEqual(len(points), 3)
        self.assertIsNone(points[0]["balance"])
        self.assertEqual(points[0]["timestamp"], points[1]["timestamp"])
        self.assertEqual(flow_buckets(rows, "ABSENT"), [])


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Run uv sync --locked for UI checks")
class DashboardTests(unittest.TestCase):
    def app(self):
        from streamlit.testing.v1 import AppTest
        return AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()

    def test_all_views_and_note_navigation_business_isolation(self):
        from sme_insight.dashboard import PAGES
        app = self.app()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.metric), 4)
        app.radio(key="navigation").set_value("Review & export").run()
        app.text_area(key="note_widget_review_notes").set_value("Business-specific note").run()
        app.text_input(key="note_widget_reviewer").set_value("Reviewer A").run()
        for page in PAGES:
            app.radio(key="navigation").set_value(page).run()
            self.assertEqual(len(app.exception), 0, page)
        self.assertEqual(app.text_area(key="note_widget_review_notes").value, "Business-specific note")
        self.assertEqual(app.text_input(key="note_widget_reviewer").value, "Reviewer A")
        app.selectbox(key="business").select("DEMO_REPAIR_SERVICE").run()
        self.assertEqual(app.text_area(key="note_widget_review_notes").value, "")
        self.assertEqual(app.text_input(key="note_widget_reviewer").value, "")

    def test_added_evidence_sections_render(self):
        app = self.app()
        expected = {"Cash flows": "Largest external transactions",
                    "Counterparties & categories": "Repeated outflow counterparties",
                    "Data quality": "Runs without supplied transactions"}
        for page, heading in expected.items():
            app.radio(key="navigation").set_value(page).run()
            self.assertEqual(len(app.exception), 0, page)
            self.assertIn(heading, [item.value for item in app.subheader], page)

    def test_ledger_filter_reset_and_business_switch(self):
        app = self.app()
        app.radio(key="navigation").set_value("Accounts & transactions").run()
        app.text_input(key="ledger_search").set_value("NO-MATCH-XYZ").run()
        self.assertTrue(any("No supplied transactions match" in item.value for item in app.info))
        next(button for button in app.button if button.label == "Reset ledger filters").click().run()
        self.assertEqual(app.text_input(key="ledger_search").value, "")
        app.text_input(key="ledger_search").set_value("NO-MATCH-XYZ").run()
        app.selectbox(key="business").select("DEMO_REPAIR_SERVICE").run()
        self.assertEqual(app.text_input(key="ledger_search").value, "")
        self.assertEqual(len(app.exception), 0)

    def test_upload_mode_and_file_change_clears_notes(self):
        app = self.app()
        app.radio(key="navigation").set_value("Review & export").run()
        app.text_area(key="note_widget_review_notes").set_value("Old file note").run()
        content = (ROOT / "sample_data" / "fabricated_transactions.csv").read_bytes() + b"\n"
        with patch("sme_insight.dashboard.Path.read_bytes", return_value=content):
            app.run()
        self.assertEqual(app.text_area(key="note_widget_review_notes").value, "")
        app.radio(key="source").set_value("Upload transaction CSV").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.metric), 0)

    def test_sparse_zero_unknown_and_ambiguous_balance_views(self):
        from sme_insight.dashboard import PAGES
        content = data(row(amount="0", balance_after="50", counterparty_id="", category="other"),
                       row(transaction_id="T2", amount="0", balance_after="60", counterparty_id="", category="other"),
                       row(transaction_id="T3", amount="0", balance_after="", counterparty_id="", category="other"))
        result = analyze(parse_csv(content), "SHOP")
        self.assertIsNone(result["account_balances"][0]["latest_observed_balance"])
        with patch("sme_insight.dashboard.Path.read_bytes", return_value=content):
            app = self.app()
            for page in PAGES:
                app.radio(key="navigation").set_value(page).run()
                self.assertEqual(len(app.exception), 0, page)


if __name__ == "__main__":
    unittest.main()
