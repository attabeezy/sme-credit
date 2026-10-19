"""Regenerate deterministic fabricated data; no source financial records used."""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["business_id", "account_id", "transaction_id", "timestamp", "direction",
          "amount", "currency", "category", "counterparty_id", "balance_after"]


def main() -> None:
    rng = random.Random(42)
    output = ROOT / "sample_data"
    output.mkdir(exist_ok=True)
    rows = []
    for business, factor in [("DEMO_MARKET_SHOP", 1.0), ("DEMO_REPAIR_SERVICE", 1.6), ("DEMO_FOOD_VENDOR", 0.65)]:
        balance = 250000
        count = 0
        for day in range(120):
            stamp = datetime(2026, 1, 1, 9) + timedelta(days=day)
            if day % 7 == 6:
                continue
            events = [("in", "customer_receipt", rng.randint(18000, 42000), f"DEMO_CUSTOMER_{rng.randint(1, 5)}"),
                      ("out", "supplier_payment", rng.randint(10000, 25000), "DEMO_SUPPLIER")]
            if day % 5 == 0:
                events.append(("out", "operating_expense", 18000, "DEMO_UTILITIES"))
            if day in (20, 50, 80, 110):
                events.append(("out", "debt_payment", 35000, "DEMO_FINANCIER"))
            if day == 10:
                events.append(("in", "owner_transfer", 60000, "DEMO_OWNER"))
            for offset, (direction, category, cents, party) in enumerate(events):
                count += 1
                cents = round(cents * factor)
                balance += cents if direction == "in" else -cents
                rows.append([business, "DEMO_ACCOUNT_1", f"DEMO_TX_{count:05d}",
                             (stamp + timedelta(hours=offset * 2)).isoformat(), direction,
                             f"{cents / 100:.2f}", "GHS", category, party, f"{balance / 100:.2f}"])
    with (output / "fabricated_transactions.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    with (output / "upload_template.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerow(["DEMO_BUSINESS", "DEMO_ACCOUNT", "DEMO_TX_001", "2026-01-01T10:00:00",
                         "in", "250.00", "GHS", "customer_receipt", "DEMO_CUSTOMER", "1000.00"])
    print(f"Wrote {len(rows)} fabricated transactions across three businesses.")


if __name__ == "__main__":
    main()
