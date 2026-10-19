"""Offline report generation without the dashboard."""

import argparse
from pathlib import Path

from .analysis import analyze, parse_csv, source_hash
from .reporting import html_report, json_report, review_bundle


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a transaction evidence report; no lending decision.")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--business", required=True)
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    content = args.csv.read_bytes()
    bundle = review_bundle(analyze(parse_csv(content), args.business, source_hash(content)))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "evidence.json").write_text(json_report(bundle), encoding="utf-8")
    (args.output / "evidence.html").write_text(html_report(bundle), encoding="utf-8")
    print(f"Evidence reports written to {args.output.resolve()}")


if __name__ == "__main__":
    main()
