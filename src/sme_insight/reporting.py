"""Portable evidence reports with clearly attributed professional notes."""

from __future__ import annotations

import csv
import html
import io
import json
from datetime import datetime, timezone
from typing import Any


def review_bundle(analysis: dict[str, Any], reviewer: str = "", notes: str = "",
                  follow_up: str = "") -> dict[str, Any]:
    """Keep human-authored interpretation separate from computed observations."""
    return {"exported_at_utc": datetime.now(timezone.utc).isoformat(),
            "analysis": analysis,
            "professional_review": {"reviewer": reviewer, "notes": notes, "follow_up": follow_up,
                                    "authorship": "User-entered; identity is not authenticated",
                                    "decision_recorded": False}}


def json_report(bundle: dict[str, Any]) -> str:
    return json.dumps(bundle, indent=2, ensure_ascii=False, allow_nan=False)


def table_csv(rows: list[dict[str, Any]]) -> str:
    """Escape spreadsheet formula prefixes in string fields on export."""
    if not rows:
        return ""
    handle = io.StringIO(newline="")
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        writer.writerow({key: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value
                         for key, value in row.items()})
    return handle.getvalue()


def html_report(bundle: dict[str, Any]) -> str:
    """Standalone printable HTML; escape all file-derived and user-entered text."""
    esc = lambda value: html.escape(str(value))
    analysis, review = bundle["analysis"], bundle["professional_review"]

    def table(rows: list[dict[str, Any]], empty: str = "No observations available.") -> str:
        if not rows:
            return f"<p>{esc(empty)}</p>"
        headers = "".join(f"<th>{esc(key.replace('_', ' '))}</th>" for key in rows[0])
        body = "".join("<tr>" + "".join(f"<td>{esc('Unavailable' if value is None else value)}</td>" for value in row.values()) + "</tr>" for row in rows)
        return f"<table><thead><tr>{headers}</tr></thead><tbody>{body}</tbody></table>"

    observations = "".join(f"<h3>{esc(item['topic'])}</h3><p>{esc(item['evidence'])}</p><p><b>For review:</b> {esc(item['question'])}</p>" for item in analysis["observations"])
    limitations = "".join(f"<li>{esc(item)}</li>" for item in analysis["limitations"])
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<title>Transaction evidence report</title><style>
body{{font:15px/1.6 system-ui;max-width:1000px;margin:40px auto;padding:24px;color:#0f172a;background:#fff}}
html{{background:#f8fafc}}h1,h2{{color:#0f766e;letter-spacing:-0.02em}}h2{{margin-top:32px;border-bottom:1px solid #e2e8f0;padding-bottom:8px}}table{{border-collapse:collapse;width:100%;font-size:13px}}
td,th{{padding:8px;border:1px solid #cbd5e1;text-align:left}}th{{background:#f1f5f9}}
.notes{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:16px}}td{{overflow-wrap:anywhere}}@media print{{html{{background:white}}body{{margin:0}}h2,h3{{break-after:avoid}}tr{{break-inside:avoid}}}}
</style><h1>SME Credit</h1><p>Transaction evidence for professional review</p>
<p><b>Business:</b> {esc(analysis['business_id'])} | <b>Currency:</b> {esc(analysis['currency'])}</p>
<p><b>Observed period:</b> {esc(analysis['coverage']['first_transaction'])} to {esc(analysis['coverage']['last_transaction'])}</p>
<p>This report contains descriptive calculations and user-entered notes. It provides no credit score, default probability, loan limit, or lending recommendation.</p>
<h2>Summary</h2>{table([{'metric': key, 'value': value} for key, value in analysis['summary'].items()])}
<h2>Monthly recorded external flows</h2>{table(analysis['monthly'])}
<h2>Transaction categories</h2>{table(analysis['categories'])}
<h2>Inflow counterparties</h2>{table(analysis['counterparties'][:10])}
<h2>Repeated outflow counterparties</h2><p>Identified payees with positive external outflows in two or more observed calendar months. Share = payee total / all external outflows × 100. Repetition does not establish a fixed obligation.</p>{table(analysis['repeated_outflow_counterparties'])}
<h2>Largest external transactions</h2><p>Up to five per direction, internal transfers excluded. Share = transaction amount / external total for its direction × 100.</p>{table(analysis['largest_transactions'])}
<h2>Runs without supplied transactions</h2><p>Longest runs of calendar days inside the observed period with no supplied records. A run is not verified inactivity.</p>{table(analysis['coverage_gaps'], 'Every calendar day in the observed period has at least one supplied transaction.')}
<h2>Account balance observations</h2>{table(analysis['account_balances'])}
<h2>Observations and review questions</h2>{observations}
<h2>Data limitations</h2><ul>{limitations}</ul>
<h2>Professional review</h2><p>Reviewer (self-entered): {esc(review['reviewer'])}</p>
<h3>Notes</h3><div class="notes">{esc(review['notes'])}</div>
<h3>Follow-up evidence requested</h3><div class="notes">{esc(review['follow_up'])}</div>
<h2>Provenance</h2><p>Analysis version: {esc(analysis['analysis_version'])}<br>
Input SHA-256: {esc(analysis['source_sha256'])}<br>Exported: {esc(bundle['exported_at_utc'])}</p></html>"""
