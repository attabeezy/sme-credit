"""Numerical, isolation, ambiguity and input-contract regression checks."""

import csv
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sme_insight.analysis import FIELDS, ValidationError, analyze, parse_csv, source_hash
from sme_insight.reporting import html_report, json_report, review_bundle, table_csv


def row(**overrides):
    result = dict(zip(FIELDS, ["SHOP", "A1", "T1", "2026-01-01T09:00:00", "in", "100.00",
                               "GHS", "customer_receipt", "C1", "100.00"]))
    result.update(overrides)
    return result


def data(*rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8")


class AnalyticsTests(unittest.TestCase):
    def test_exact_cash_flow_and_internal_transfer_exclusion(self):
        content = data(row(),
                       row(transaction_id="T2", timestamp="2026-01-02", direction="out", amount="40.00", category="supplier_payment"),
                       row(transaction_id="T3", timestamp="2026-01-03", amount="50.00", category="internal_transfer"),
                       row(transaction_id="T4", account_id="A2", timestamp="2026-01-03", direction="out", amount="50.00", category="internal_transfer"),
                       row(transaction_id="T5", timestamp="2026-02-01", amount="100.00"),
                       row(transaction_id="T6", timestamp="2026-02-02", direction="out", amount="60.00", category="debt_payment"))
        result = analyze(parse_csv(content), "SHOP", source_hash(content))
        summary = result["summary"]
        self.assertEqual((summary["recorded_inflows"], summary["recorded_outflows"]), (250, 150))
        self.assertEqual((summary["external_inflows"], summary["external_outflows"], summary["net_external_flow"]), (200, 100, 100))
        self.assertEqual(sum(item["net_external_flow"] for item in result["monthly"]), 100)
        self.assertEqual(summary["accounts"], 2)

    def test_decimal_cents(self):
        result = analyze(parse_csv(data(row(amount="0.10"), row(transaction_id="T2", amount="0.20"))), "SHOP")
        self.assertEqual(result["summary"]["external_inflows"], 0.3)

    def test_window_boundaries(self):
        tx = parse_csv(data(row(timestamp="2026-01-01", amount="200"),
                            row(transaction_id="T2", timestamp="2026-01-30", amount="100"),
                            row(transaction_id="T3", timestamp="2026-01-31", amount="400"),
                            row(transaction_id="T4", timestamp="2026-03-01", amount="200")))
        comparison = analyze(tx, "SHOP")["comparison"]
        self.assertEqual(comparison["previous_inflows"], 300)
        self.assertEqual(comparison["current_inflows"], 600)
        self.assertEqual(comparison["inflow_change_pct"], 100)

    def test_short_window_withholds_change(self):
        result = analyze(parse_csv(data(row())), "SHOP")
        self.assertIsNone(result["comparison"]["inflow_change_pct"])
        self.assertFalse(result["comparison"]["span_covers_both_windows"])

    def test_zero_inflows_and_outflows_have_no_invalid_ratios(self):
        result = analyze(parse_csv(data(row(amount="0"))), "SHOP")
        self.assertEqual(result["counterparties"], [])
        self.assertIsNone(result["summary"]["inflow_outflow_ratio"])
        self.assertIsNone(result["summary"]["daily_recorded_inflow_cv"])
        self.assertEqual(result["largest_transactions"], [])
        self.assertEqual(result["repeated_outflow_counterparties"], [])
        json.dumps(result, allow_nan=False)

    def test_balance_ambiguity_and_signed_balances(self):
        result = analyze(parse_csv(data(row(balance_after="-20"), row(transaction_id="T2", balance_after="80"))), "SHOP")
        balance = result["account_balances"][0]
        self.assertEqual(balance["minimum_observed_balance"], -20)
        self.assertEqual(balance["negative_observations"], 1)
        self.assertIsNone(balance["latest_observed_balance"])
        self.assertTrue(balance["latest_timestamp_ambiguous"])

    def test_missing_balances_not_fabricated(self):
        result = analyze(parse_csv(data(row(balance_after=""))), "SHOP")
        self.assertEqual(result["account_balances"], [])
        self.assertEqual(result["summary"]["missing_balance_transactions"], 1)

    def test_business_isolation_and_currency_separation(self):
        result = analyze(parse_csv(data(row(), row(business_id="OTHER", currency="USD", amount="99999"))), "SHOP")
        self.assertEqual(result["summary"]["external_inflows"], 100)
        self.assertEqual(result["currency"], "GHS")

    def test_unknown_counterparty_denominator_is_explicit(self):
        result = analyze(parse_csv(data(row(), row(transaction_id="T2", counterparty_id="", amount="300"))), "SHOP")
        self.assertEqual(result["summary"]["identified_inflow_coverage_pct"], 25)
        self.assertEqual(result["counterparties"][0]["share_of_known_inflows_pct"], 100)

    def test_month_gaps_are_visible(self):
        result = analyze(parse_csv(data(row(), row(transaction_id="T2", timestamp="2026-03-01"))), "SHOP")
        self.assertEqual(result["monthly"][1]["month"], "2026-02")
        self.assertEqual(result["monthly"][1]["transactions"], 0)

    def test_coverage_gaps_are_located_and_ranked(self):
        content = data(row(timestamp="2026-01-01"),
                       row(transaction_id="T2", timestamp="2026-01-02", amount="0"),
                       row(transaction_id="T3", timestamp="2026-01-06", category="internal_transfer"),
                       row(transaction_id="T4", timestamp="2026-01-08"),
                       row(transaction_id="T5", timestamp="2026-01-12"))
        result = analyze(parse_csv(content), "SHOP")
        gaps = result["coverage_gaps"]
        self.assertEqual(gaps, [{"start": "2026-01-03", "end": "2026-01-05", "days": 3},
                                {"start": "2026-01-09", "end": "2026-01-11", "days": 3},
                                {"start": "2026-01-07", "end": "2026-01-07", "days": 1}])
        self.assertEqual(result["coverage"]["longest_gap_days"], 3)
        self.assertEqual(sum(gap["days"] for gap in gaps), result["coverage"]["days_without_supplied_transactions"])
        self.assertIn("3 calendar days (2026-01-03 to 2026-01-05)", result["observations"][1]["evidence"])

    def test_no_coverage_gaps_for_contiguous_dates(self):
        result = analyze(parse_csv(data(row(), row(transaction_id="T2", timestamp="2026-01-02"))), "SHOP")
        self.assertEqual(result["coverage_gaps"], [])
        self.assertEqual(result["coverage"]["longest_gap_days"], 0)
        self.assertNotIn("Longest run", result["observations"][1]["evidence"])

    def test_largest_external_transactions_and_shares(self):
        inflows = [row(transaction_id=f"I{amount}", timestamp=f"2026-01-{amount // 10:02d}", amount=str(amount))
                   for amount in (10, 20, 30, 40, 50, 60)]
        content = data(*inflows,
                       row(transaction_id="X1", amount="5000", category="internal_transfer"),
                       row(transaction_id="O1", direction="out", amount="25", category="supplier_payment", counterparty_id=""),
                       row(transaction_id="O2", direction="out", amount="0", category="supplier_payment"),
                       row(transaction_id="X2", direction="out", amount="1000", category="internal_transfer"))
        result = analyze(parse_csv(content), "SHOP")
        largest = result["largest_transactions"]
        self.assertEqual([(item["direction"], item["amount"]) for item in largest],
                         [("in", 60), ("in", 50), ("in", 40), ("in", 30), ("in", 20), ("out", 25)])
        self.assertEqual(largest[0]["share_of_external_direction_pct"], 28.57)
        self.assertEqual(largest[-1]["share_of_external_direction_pct"], 100)
        self.assertIsNone(largest[-1]["counterparty_id"])
        self.assertEqual(largest[0]["timestamp"], "2026-01-06T00:00:00")
        evidence = next(item["evidence"] for item in result["observations"] if item["topic"] == "Largest external transactions")
        self.assertIn("Top 5 external inflows: 200.00 GHS (95.24% of external inflows); largest 60.00 on 2026-01-06", evidence)
        self.assertIn("Top 1 external outflows: 25.00 GHS (100.00% of external outflows)", evidence)
        self.assertIn("Period: 2026-01-01 to 2026-01-06; internal transfers excluded.", evidence)

    def test_repeated_outflow_counterparties(self):
        out = dict(direction="out", category="supplier_payment")
        content = data(row(transaction_id="S1A", timestamp="2026-01-05", amount="10", counterparty_id="S1", **out),
                       row(transaction_id="S1B", timestamp="2026-02-05", amount="20", counterparty_id="S1", **out),
                       row(transaction_id="S1C", timestamp="2026-02-06", amount="5", counterparty_id="S1",
                           direction="out", category="operating_expense"),
                       row(transaction_id="S2A", timestamp="2026-01-07", amount="40", counterparty_id="S2", **out),
                       row(transaction_id="S2B", timestamp="2026-02-07", amount="0", counterparty_id="S2", **out),
                       row(transaction_id="U1", timestamp="2026-01-08", amount="7", counterparty_id="", **out),
                       row(transaction_id="U2", timestamp="2026-03-08", amount="8", counterparty_id="", **out),
                       row(transaction_id="X1", timestamp="2026-01-09", amount="70", counterparty_id="S3",
                           direction="out", category="internal_transfer"),
                       row(transaction_id="X2", timestamp="2026-03-09", amount="70", counterparty_id="S3",
                           direction="out", category="internal_transfer"),
                       row(transaction_id="S4A", timestamp="2026-01-10", amount="50", counterparty_id="S4",
                           direction="out", category="debt_payment"),
                       row(transaction_id="S4B", timestamp="2026-03-10", amount="50", counterparty_id="S4",
                           direction="out", category="debt_payment"),
                       row(transaction_id="C1", timestamp="2026-03-20"))
        result = analyze(parse_csv(content), "SHOP")
        self.assertEqual(result["summary"]["external_outflows"], 190)
        self.assertEqual(result["repeated_outflow_counterparties"], [
            {"counterparty_id": "S4", "months_with_outflows": 2, "months_observed": 3, "outflow_transactions": 2,
             "total_outflows": 100, "share_of_external_outflows_pct": 52.63, "categories": "debt_payment"},
            {"counterparty_id": "S1", "months_with_outflows": 2, "months_observed": 3, "outflow_transactions": 3,
             "total_outflows": 35, "share_of_external_outflows_pct": 18.42,
             "categories": "operating_expense, supplier_payment"}])
        evidence = next(item["evidence"] for item in result["observations"] if item["topic"] == "Repeated outflow counterparties")
        self.assertIn("2 identified counterparties received external outflows in two or more of 3 observed calendar months", evidence)
        self.assertIn("135.00 GHS (71.05% of external outflows)", evidence)

    def test_sample_three_businesses_and_no_decisions(self):
        content = (ROOT / "sample_data" / "fabricated_transactions.csv").read_bytes()
        rows = parse_csv(content)
        self.assertEqual(len({item.business_id for item in rows}), 3)
        result = analyze(rows, "DEMO_MARKET_SHOP", source_hash(content))
        self.assertEqual(result["coverage"]["observed_calendar_days"], 120)
        self.assertEqual(result["source_sha256"], source_hash(content))
        self.assertNotIn("risk_score", result)
        self.assertNotIn("decision", result)
        self.assertEqual(result["largest_transactions"][0]["category"], "owner_transfer")
        self.assertEqual({item["counterparty_id"] for item in result["repeated_outflow_counterparties"]},
                         {"DEMO_SUPPLIER", "DEMO_UTILITIES", "DEMO_FINANCIER"})


class ValidationTests(unittest.TestCase):
    def test_bad_rows(self):
        invalid = [dict(amount="-1"), dict(amount="NaN"), dict(amount="Infinity"),
                   dict(amount="1000000000001"), dict(amount="1.005"), dict(amount="x"),
                   dict(direction="debit"), dict(category="unknown"), dict(category="debt_payment"),
                   dict(currency="GH"), dict(timestamp="01/02/2026"),
                   dict(timestamp="2026-01-01T10:00:00+00:00"), dict(business_id=""),
                   dict(balance_after="-1.005")]
        for change in invalid:
            with self.subTest(change=change), self.assertRaises(ValidationError):
                parse_csv(data(row(**change)))

    def test_duplicate_ids_rejected_within_account(self):
        with self.assertRaisesRegex(ValidationError, "duplicate transaction"):
            parse_csv(data(row(), row()))

    def test_same_transaction_id_across_accounts_allowed(self):
        self.assertEqual(len(parse_csv(data(row(), row(account_id="A2")))), 2)

    def test_mixed_currency_for_same_business_rejected(self):
        with self.assertRaisesRegex(ValidationError, "mixed currencies"):
            parse_csv(data(row(), row(transaction_id="T2", currency="USD")))

    def test_utf8_bom_supported(self):
        self.assertEqual(len(parse_csv(b"\xef\xbb\xbf" + data(row()))), 1)

    def test_header_only_missing_header_and_encoding(self):
        for content in [b"", b"a,b\n1,2", data(), b"\xff", b"\x00"]:
            with self.subTest(content=content), self.assertRaises(ValidationError):
                parse_csv(content)

    def test_duplicate_headers_and_malformed_rows(self):
        content = data(row())
        for invalid in [content.replace(b"amount,currency", b"amount,amount"),
                        content.rstrip() + b",extra\n", content.replace(b",100.00\r\n", b"\r\n")]:
            with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
                parse_csv(invalid)

    def test_maximum_span(self):
        with self.assertRaisesRegex(ValidationError, "3,660"):
            parse_csv(data(row(), row(transaction_id="T2", timestamp="2050-01-01")))

    def test_optional_columns_can_be_omitted(self):
        text = "business_id,account_id,transaction_id,timestamp,direction,amount,currency\nB,A,T,2026-01-01,in,20,GHS\n"
        result = analyze(parse_csv(text.encode()), "B")
        self.assertEqual(result["summary"]["unclassified_transactions"], 1)


class ReportTests(unittest.TestCase):
    def test_html_escapes_user_and_file_content(self):
        result = analyze(parse_csv(data(row(business_id="<script>alert(1)</script>"))), "<script>alert(1)</script>")
        report = html_report(review_bundle(result, "Reviewer", "<img src=x onerror=alert(1)>", "Need statements"))
        self.assertNotIn("<script>", report)
        self.assertNotIn("<img", report)
        self.assertIn("&lt;script&gt;", report)
        self.assertIn("Need statements", report)

    def test_html_includes_new_evidence_sections_escaped(self):
        content = data(row(direction="out", category="supplier_payment", counterparty_id="<b>pay</b>"),
                       row(transaction_id="T2", timestamp="2026-02-03", direction="out",
                           category="supplier_payment", counterparty_id="<b>pay</b>"))
        report = html_report(review_bundle(analyze(parse_csv(content), "SHOP")))
        for heading in ("Runs without supplied transactions", "Largest external transactions",
                        "Repeated outflow counterparties"):
            self.assertIn(heading, report)
        self.assertNotIn("<b>pay</b>", report)
        self.assertIn("&lt;b&gt;pay&lt;/b&gt;", report)

    def test_json_separates_human_notes_and_computed_evidence(self):
        result = analyze(parse_csv(data(row())), "SHOP")
        bundle = json.loads(json_report(review_bundle(result, "Expert", "Verify invoice")))
        self.assertEqual(bundle["professional_review"]["notes"], "Verify invoice")
        self.assertFalse(bundle["professional_review"]["decision_recorded"])
        self.assertNotIn("notes", bundle["analysis"])

    def test_csv_spreadsheet_formula_escaped(self):
        text = table_csv([{"counterparty": "=1+2", "amount": -10}, {"counterparty": "  @SUM(A1)", "amount": 2}])
        exported = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(exported[0]["counterparty"], "'=1+2")
        self.assertEqual(exported[0]["amount"], "-10")
        self.assertTrue(exported[1]["counterparty"].startswith("'"))


if __name__ == "__main__":
    unittest.main()
