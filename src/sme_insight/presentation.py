"""Session-only chart and ledger projections of validated, isolated evidence."""

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal


def flow_buckets(rows, business_id, frequency="Monthly"):
    """Calendar buckets; weeks start Monday. Include zero recorded-flow buckets."""
    selected = [row for row in rows if row.business_id == business_id]
    if not selected:
        return []
    if frequency not in {"Daily", "Weekly", "Monthly"}:
        raise ValueError("Unsupported chart frequency")

    def bucket(day):
        if frequency == "Monthly":
            return day.replace(day=1)
        return day - timedelta(days=day.weekday()) if frequency == "Weekly" else day

    first = min(row.timestamp.date() for row in selected)
    last = max(row.timestamp.date() for row in selected)
    totals = defaultdict(lambda: {"in": Decimal(0), "out": Decimal(0)})
    for row in selected:
        if row.category != "internal_transfer":
            totals[bucket(row.timestamp.date())][row.direction] += row.amount
    cursor = bucket(first)
    result = []
    while cursor <= last:
        if frequency == "Monthly":
            next_day = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        else:
            next_day = cursor + timedelta(days=7 if frequency == "Weekly" else 1)
        for direction, label in (("in", "External inflows"), ("out", "External outflows")):
            result.append({"period": cursor.isoformat(),
                           "period_end": (next_day - timedelta(days=1)).isoformat(),
                           "flow": label, "amount": float(totals[cursor][direction]),
                           "currency": selected[0].currency,
                           "partial_period": cursor < first or next_day - timedelta(days=1) > last})
        cursor = next_day
    return result


def ledger_rows(rows, business_id, *, account=None, start=None, end=None,
                direction=None, category=None, counterparty=None, search=""):
    """Filter one business only; retain unknown fields and source precision."""
    result = []
    for row in sorted(rows, key=lambda item: (item.timestamp, item.account_id, item.transaction_id), reverse=True):
        if row.business_id != business_id:
            continue
        if account is not None and row.account_id != account:
            continue
        if start is not None and row.timestamp.date() < start:
            continue
        if end is not None and row.timestamp.date() > end:
            continue
        if direction is not None and row.direction != direction:
            continue
        if category is not None and row.category != category:
            continue
        if counterparty is not None and row.counterparty_id != counterparty:
            continue
        if search.casefold() not in " ".join((row.transaction_id, row.account_id, row.counterparty_id, row.category)).casefold():
            continue
        result.append({"timestamp": row.timestamp.isoformat(), "transaction_id": row.transaction_id,
                       "account_id": row.account_id, "direction": row.direction,
                       "amount": str(row.amount), "currency": row.currency,
                       "category": row.category, "counterparty_id": row.counterparty_id or None,
                       "balance_after": str(row.balance_after) if row.balance_after is not None else None})
    return result


def balance_points(rows, business_id, account_id):
    """Unconnected observations, retaining every tied timestamp and missing value."""
    return [{"timestamp": row.timestamp.isoformat(), "transaction_id": row.transaction_id,
             "balance": float(row.balance_after) if row.balance_after is not None else None,
             "currency": row.currency}
            for row in sorted(rows, key=lambda item: (item.timestamp, item.transaction_id))
            if row.business_id == business_id and row.account_id == account_id]
