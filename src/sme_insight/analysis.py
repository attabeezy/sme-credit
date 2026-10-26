"""Validated, deterministic analytics. No trained model or lending decision."""

from __future__ import annotations

import csv
import hashlib
import io
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from statistics import pstdev, mean
from typing import Any

VERSION = "0.2.0"
MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 100_000
TOP_N = 5
FIELDS = ["business_id", "account_id", "transaction_id", "timestamp", "direction",
          "amount", "currency", "category", "counterparty_id", "balance_after"]
REQUIRED = set(FIELDS[:7])
CATEGORIES = {"customer_receipt", "supplier_payment", "operating_expense",
              "financing_inflow", "debt_payment", "owner_transfer", "internal_transfer", "other"}
EXPECTED_DIRECTION = {"customer_receipt": "in", "financing_inflow": "in",
                      "supplier_payment": "out", "operating_expense": "out", "debt_payment": "out"}
ZERO = Decimal("0")


class ValidationError(ValueError):
    """An actionable input-contract error."""


@dataclass(frozen=True)
class Transaction:
    business_id: str
    account_id: str
    transaction_id: str
    timestamp: datetime
    direction: str
    amount: Decimal
    currency: str
    category: str
    counterparty_id: str
    balance_after: Decimal | None


def _money(value: str, field: str, row: int, signed: bool = False) -> Decimal:
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValidationError(f"Row {row}: {field} must be a plain decimal number.") from exc
    if (not number.is_finite() or abs(number) > Decimal("1000000000000")
            or (not signed and number < ZERO)):
        raise ValidationError(f"Row {row}: invalid {field}; use a finite {'signed' if signed else 'non-negative'} amount.")
    if number != number.quantize(Decimal("0.01")):
        raise ValidationError(f"Row {row}: {field} must have at most two decimal places.")
    return number


def parse_csv(content: bytes) -> list[Transaction]:
    """Read UTF-8 canonical CSV, fail closed on ambiguous or inconsistent rows."""
    if len(content) > MAX_BYTES:
        raise ValidationError("CSV exceeds the 20 MiB limit.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError("Save the file as UTF-8 CSV.") from exc
    if "\x00" in text:
        raise ValidationError("CSV contains null bytes.")
    reader = csv.DictReader(io.StringIO(text), strict=True)
    try:
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValidationError("CSV column names must be unique.")
        missing = REQUIRED - set(headers)
        if missing:
            raise ValidationError("Missing columns: " + ", ".join(sorted(missing)))
        rows, seen, currencies, spans = [], set(), defaultdict(set), {}
        for row_number, raw in enumerate(reader, 2):
            if len(rows) >= MAX_ROWS:
                raise ValidationError("CSV exceeds the 100,000-transaction limit.")
            if None in raw or any(value is None for value in raw.values()):
                raise ValidationError(f"Row {row_number}: column count does not match the header.")
            row = {key: value.strip() for key, value in raw.items()}
            if any(not row[key] for key in REQUIRED):
                raise ValidationError(f"Row {row_number}: required values cannot be blank.")
            if any(len(value) > 256 for value in row.values()):
                raise ValidationError(f"Row {row_number}: values must be at most 256 characters.")
            identity = (row["business_id"], row["account_id"], row["transaction_id"])
            if identity in seen:
                raise ValidationError(f"Row {row_number}: duplicate transaction ID within this business/account.")
            seen.add(identity)
            try:
                stamp = datetime.fromisoformat(row["timestamp"])
            except ValueError as exc:
                raise ValidationError(f"Row {row_number}: use an ISO timestamp, e.g. 2026-01-31T14:30:00.") from exc
            if stamp.tzinfo is not None:
                raise ValidationError(f"Row {row_number}: use local statement timestamps without timezone offsets.")
            business = row["business_id"]
            lower, upper = spans.get(business, (stamp.date(), stamp.date()))
            spans[business] = min(lower, stamp.date()), max(upper, stamp.date())
            if (spans[business][1] - spans[business][0]).days > 3660:
                raise ValidationError("A business history may span at most 3,660 days; split longer histories.")
            direction = row["direction"].lower()
            if direction not in {"in", "out"}:
                raise ValidationError(f"Row {row_number}: direction must be in or out.")
            currency = row["currency"].upper()
            if len(currency) != 3 or not currency.isascii() or not currency.isalpha():
                raise ValidationError(f"Row {row_number}: use a three-letter currency code.")
            currencies[row["business_id"]].add(currency)
            if len(currencies[row["business_id"]]) > 1:
                raise ValidationError(f"Row {row_number}: mixed currencies within one business are unsupported; separate and review them.")
            category = row.get("category", "").lower() or "other"
            if category not in CATEGORIES:
                raise ValidationError(f"Row {row_number}: unsupported category '{category}'. See docs/INPUT_SCHEMA.md.")
            if category in EXPECTED_DIRECTION and EXPECTED_DIRECTION[category] != direction:
                raise ValidationError(f"Row {row_number}: {category} conflicts with direction {direction}.")
            rows.append(Transaction(
                row["business_id"], row["account_id"], row["transaction_id"], stamp,
                direction, _money(row["amount"], "amount", row_number), currency, category,
                row.get("counterparty_id", ""),
                _money(row["balance_after"], "balance_after", row_number, signed=True)
                if row.get("balance_after") else None,
            ))
    except csv.Error as exc:
        raise ValidationError(f"Malformed CSV: {exc}") from exc
    if not rows:
        raise ValidationError("CSV contains no transactions.")
    return sorted(rows, key=lambda item: (item.business_id, item.timestamp, item.account_id, item.transaction_id))


def _total(rows: list[Transaction], direction: str) -> Decimal:
    return sum((row.amount for row in rows if row.direction == direction), ZERO)


def _percent(part: Decimal | int, total: Decimal | int) -> float | None:
    return round(float(part / total * 100), 2) if total else None


def _count(number: int, singular: str, plural: str) -> str:
    return f"{number} {singular if number == 1 else plural}"


def _coverage_gaps(active_dates: set[date]) -> list[dict[str, Any]]:
    """Runs of calendar days without supplied transactions, longest first, then earliest."""
    days = sorted(active_dates)
    gaps, cursor = [], days[0]
    for day in days:
        if day > cursor:
            gaps.append({"start": cursor.isoformat(), "end": (day - timedelta(days=1)).isoformat(),
                         "days": (day - cursor).days})
        cursor = day + timedelta(days=1)
    return sorted(gaps, key=lambda gap: (-gap["days"], gap["start"]))[:TOP_N]


def _largest(external: list[Transaction], direction: str) -> list[Transaction]:
    """Largest positive external transactions in one direction; ties keep chronological order."""
    return sorted((row for row in external if row.direction == direction and row.amount > ZERO),
                  key=lambda row: (-row.amount, row.timestamp, row.account_id, row.transaction_id))[:TOP_N]


def _repeated_outflows(external: list[Transaction], months_observed: int,
                       outgoing: Decimal) -> list[dict[str, Any]]:
    """Identified payees with positive external outflows in two or more calendar months."""
    by_party = defaultdict(list)
    for row in external:
        if row.direction == "out" and row.counterparty_id and row.amount > ZERO:
            by_party[row.counterparty_id].append(row)
    repeated = []
    for party, group in by_party.items():
        months = {row.timestamp.strftime("%Y-%m") for row in group}
        if len(months) >= 2:
            total = _total(group, "out")
            repeated.append({"counterparty_id": party, "months_with_outflows": len(months),
                             "months_observed": months_observed, "outflow_transactions": len(group),
                             "total_outflows": float(total),
                             "share_of_external_outflows_pct": _percent(total, outgoing),
                             "categories": ", ".join(sorted({row.category for row in group}))})
    return sorted(repeated, key=lambda item: (-item["months_with_outflows"], -item["total_outflows"],
                                              item["counterparty_id"]))


def analyze(rows: list[Transaction], business_id: str, source_sha256: str = "") -> dict[str, Any]:
    """Summarize one business; missing records never imply confirmed inactivity."""
    tx = sorted((row for row in rows if row.business_id == business_id),
                key=lambda row: (row.timestamp, row.account_id, row.transaction_id))
    if not tx:
        raise ValidationError("No transactions for this business.")
    start, end = tx[0].timestamp.date(), tx[-1].timestamp.date()
    days = (end - start).days + 1
    external = [row for row in tx if row.category != "internal_transfer"]
    incoming, outgoing = _total(external, "in"), _total(external, "out")
    monthly = defaultdict(list)
    for row in tx:
        monthly[row.timestamp.strftime("%Y-%m")].append(row)
    # Include months with no supplied rows so gaps are visible.
    cursor = start.replace(day=1)
    while cursor <= end:
        monthly[cursor.strftime("%Y-%m")]
        cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
    month_rows = []
    for month, group in sorted(monthly.items()):
        ext = [row for row in group if row.category != "internal_transfer"]
        ins, outs = _total(ext, "in"), _total(ext, "out")
        month_rows.append({"month": month, "external_inflows": float(ins),
                           "external_outflows": float(outs), "net_external_flow": float(ins - outs),
                           "transactions": len(group)})
    current_start, previous_start = end - timedelta(days=29), end - timedelta(days=59)
    current = [row for row in external if current_start <= row.timestamp.date() <= end]
    previous = [row for row in external if previous_start <= row.timestamp.date() < current_start]
    current_in, previous_in = _total(current, "in"), _total(previous, "in")
    windows_comparable = start <= previous_start
    change = _percent(current_in - previous_in, previous_in) if windows_comparable else None
    known = [row for row in external if row.direction == "in" and row.counterparty_id and row.amount > ZERO]
    by_party = defaultdict(lambda: ZERO)
    for row in known:
        by_party[row.counterparty_id] += row.amount
    concentration = [{"counterparty_id": party, "inflows": float(amount),
                      "share_of_known_inflows_pct": _percent(amount, sum(by_party.values(), ZERO))}
                     for party, amount in sorted(by_party.items(), key=lambda pair: (-pair[1], pair[0]))]
    balances = []
    by_account = defaultdict(list)
    for row in tx:
        by_account[row.account_id].append(row)
    for account, account_rows in sorted(by_account.items()):
        observed = [row for row in account_rows if row.balance_after is not None]
        if observed:
            latest_stamp = observed[-1].timestamp
            latest = [row for row in observed if row.timestamp == latest_stamp]
            balances.append({"account_id": account, "balance_observations": len(observed),
                             "minimum_observed_balance": float(min(row.balance_after for row in observed)),
                             "latest_observed_balance": float(latest[0].balance_after) if len(latest) == 1 else None,
                             "latest_observation_at": latest_stamp.isoformat(),
                             "negative_observations": sum(row.balance_after < ZERO for row in observed),
                             "latest_timestamp_ambiguous": len(latest) > 1})
    categories = []
    for category in sorted({row.category for row in tx}):
        group = [row for row in tx if row.category == category]
        categories.append({"category": category, "inflows": float(_total(group, "in")),
                           "outflows": float(_total(group, "out")), "transactions": len(group)})
    daily = defaultdict(lambda: ZERO)
    for row in external:
        if row.direction == "in":
            daily[row.timestamp.date()] += row.amount
    values = [float(daily[start + timedelta(days=offset)]) for offset in range(days)]
    avg = mean(values)
    issues = ["Coverage is the first-to-last supplied transaction, not verified statement completeness.",
              "Inflow is not verified sales; net flow is not profit or disposable income.",
              "Only explicitly tagged internal transfers are excluded from external flows.",
              "Transaction categories and counterparties are supplied labels, not independently verified."]
    unclassified = sum(row.category == "other" for row in tx)
    missing_balance = sum(row.balance_after is None for row in tx)
    if days < 60:
        issues.append("Fewer than 60 observed calendar days: the two 30-day windows are not comparable.")
    if unclassified:
        issues.append(f"{unclassified} transactions are unclassified ('other'); operating-flow interpretation is incomplete.")
    if missing_balance:
        issues.append(f"{missing_balance} transactions have no balance; no daily or combined account balance is inferred.")
    if any(row["latest_timestamp_ambiguous"] for row in balances):
        issues.append("Some latest account balances have tied timestamps; latest values are withheld for those accounts.")
    active_dates = {row.timestamp.date() for row in tx}
    activity_days = len(active_dates)
    gaps = _coverage_gaps(active_dates)
    coverage_evidence = f"Transactions appear on {activity_days} of {days} calendar days between {start} and {end}."
    if gaps:
        coverage_evidence += (f" Longest run without supplied transactions: {_count(gaps[0]['days'], 'calendar day', 'calendar days')}"
                              f" ({gaps[0]['start']} to {gaps[0]['end']}).")
    currency = tx[0].currency
    observations = [
        {"topic": "Recorded external cash flow",
         "evidence": f"{incoming:.2f} in and {outgoing:.2f} out; net {incoming-outgoing:.2f} {currency} across {days} observed calendar days.",
         "question": "Which inflows are sales, borrowing, owner funding, or transfers? Which business costs occur outside these accounts?"},
        {"topic": "Coverage and activity", "evidence": coverage_evidence,
         "question": "Does the supplied file cover every relevant account and the full statement period, including cash activity?"},
        {"topic": "Recent recorded inflows",
         "evidence": f"Last 30 calendar days: {current_in:.2f}; preceding 30 days: {previous_in:.2f}. "
                     + (f"Change: {change:+.2f}%." if change is not None else "Percentage change withheld: insufficient span or zero comparison inflows."),
         "question": "Do timing, seasonality, missing records, or one-off transactions explain the difference?"},
    ]
    if concentration:
        observations.append({"topic": "Known inflow counterparties",
                             "evidence": f"Largest known counterparty accounts for {concentration[0]['share_of_known_inflows_pct']:.2f}% of identified external inflows. Identified inflows cover {_percent(sum(by_party.values(), ZERO), incoming):.2f}% of all external inflows.",
                             "question": "Are counterparty identifiers stable, and what is the nature and continuity of these receipts?"})
    direction_totals = {"in": incoming, "out": outgoing}
    largest = {direction: _largest(external, direction) for direction in ("in", "out")}
    largest_rows = [{"direction": direction, "timestamp": row.timestamp.isoformat(), "account_id": row.account_id,
                     "transaction_id": row.transaction_id, "amount": float(row.amount), "category": row.category,
                     "counterparty_id": row.counterparty_id or None,
                     "share_of_external_direction_pct": _percent(row.amount, direction_totals[direction])}
                    for direction, group in largest.items() for row in group]
    largest_evidence = []
    for direction, label in (("in", "inflows"), ("out", "outflows")):
        group = largest[direction]
        if group:
            top = sum((row.amount for row in group), ZERO)
            largest_evidence.append(
                f"Top {len(group)} external {label}: {top:.2f} {currency} ({_percent(top, direction_totals[direction]):.2f}% of external {label});"
                f" largest {group[0].amount:.2f} on {group[0].timestamp.date()} ({group[0].category}).")
    if largest_evidence:
        largest_evidence.append(f"Period: {start} to {end}; internal transfers excluded.")
        observations.append({"topic": "Largest external transactions", "evidence": " ".join(largest_evidence),
                             "question": "Which of the largest transactions are one-off events such as owner funding, borrowing or asset sales, and how do they affect the period totals?"})
    repeated = _repeated_outflows(external, len(month_rows), outgoing)
    if repeated:
        repeated_ids = {item["counterparty_id"] for item in repeated}
        repeated_total = _total([row for row in external if row.counterparty_id in repeated_ids], "out")
        observations.append({"topic": "Repeated outflow counterparties",
                             "evidence": f"{_count(len(repeated), 'identified counterparty', 'identified counterparties')} received external outflows in two or more of {len(month_rows)} observed calendar months, totalling {repeated_total:.2f} {currency} ({_percent(repeated_total, outgoing):.2f}% of external outflows).",
                             "question": "Which repeated payments are contractual obligations such as rent, wages or loan repayments, and are other obligations paid from accounts not supplied?"})
    return {
        "analysis_version": VERSION, "purpose": "Evidence for professional review; no lending recommendation",
        "business_id": business_id, "currency": currency, "source_sha256": source_sha256,
        "coverage": {"first_transaction": start.isoformat(), "last_transaction": end.isoformat(),
                     "observed_calendar_days": days, "days_with_transactions": activity_days,
                     "days_without_supplied_transactions": days - activity_days,
                     "longest_gap_days": gaps[0]["days"] if gaps else 0,
                     "statement_completeness_verified": False},
        "summary": {"transactions": len(tx), "accounts": len({row.account_id for row in tx}),
                    "recorded_inflows": float(_total(tx, "in")), "recorded_outflows": float(_total(tx, "out")),
                    "external_inflows": float(incoming), "external_outflows": float(outgoing),
                    "net_external_flow": float(incoming - outgoing),
                    "inflow_outflow_ratio": round(float(incoming / outgoing), 4) if outgoing else None,
                    "daily_recorded_inflow_cv": round(pstdev(values) / avg, 4) if avg else None,
                    "unclassified_transactions": unclassified, "missing_balance_transactions": missing_balance,
                    "identified_inflow_coverage_pct": _percent(sum(by_party.values(), ZERO), incoming)},
        "comparison": {"current_start": current_start.isoformat(), "current_end": end.isoformat(),
                       "previous_start": previous_start.isoformat(), "previous_end": (current_start - timedelta(days=1)).isoformat(),
                       "current_inflows": float(current_in), "previous_inflows": float(previous_in),
                       "span_covers_both_windows": windows_comparable, "inflow_change_pct": change},
        "monthly": month_rows, "categories": categories, "counterparties": concentration,
        "repeated_outflow_counterparties": repeated, "largest_transactions": largest_rows,
        "coverage_gaps": gaps, "account_balances": balances, "observations": observations, "limitations": issues,
    }


def source_hash(content: bytes) -> str:
    """Fingerprint exactly the bytes analyzed; never include the raw file in logs."""
    return hashlib.sha256(content).hexdigest()
