# Calculation reference

All results concern the selected business and its supplied accounts in one
currency. Monetary sums use Python `Decimal` with no binary floating-point
addition of money; results are converted to floats for presentation/export.
Amounts are unadjusted nominal values. No ML, financial scoring, causal
inference or hidden classification is used.

| Metric | Definition and interpretation |
|---|---|
| Recorded inflows/outflows | Sum amounts for the respective direction, including all categories |
| External inflows/outflows | Same sum after excluding `internal_transfer`; includes financing, owner transfers and unclassified records |
| Net external flow | External inflows minus external outflows; not profit, free cash flow or capacity to repay |
| Inflow/outflow ratio | External inflows / external outflows; unavailable when outflows are zero; not debt-service coverage |
| Observed calendar days | Inclusive days from first through last supplied transaction |
| Days with transactions | Distinct dates appearing in the selected business records, including zero-value records |
| Days without supplied transactions | Observed calendar days minus transaction dates; not verified inactivity |
| Monthly flows | External-flow sums by calendar month; absent months between endpoints are shown as zero recorded flow |
| Recent comparison | Last 30 inclusive calendar days ending on last transaction date versus the preceding 30 days |
| Inflow change | `(current - previous) / previous × 100`; withheld unless observed span covers both windows and previous inflows are positive |
| Daily recorded inflow CV | Population standard deviation / mean of daily external inflows over the observed span; days without supplied inflows use zero recorded inflow; unavailable when mean is zero |
| Counterparty shares | Positive external inflow per known ID / all positive external inflows with known IDs; not share of total sales |
| Identified inflow coverage | Known-counterparty external inflows / all external inflows × 100; unavailable when there are no external inflows |
| Minimum observed balance | Lowest supplied post-transaction balance in an account; not an intraday or daily minimum |
| Latest observed balance | Balance at the latest timestamp with a supplied balance, not necessarily latest transaction; withheld if multiple records tie at that timestamp |
| Negative balance observations | Count of supplied negative post-transaction balances; not overdraft days |

Monthly boundary periods may be partial. A 60-day observed span establishes
only date-window availability, not record completeness. Trend percentages
should be interpreted alongside activity coverage and source corroboration.
Balances are never summed across accounts because observations are not
synchronized. Missing balances do not become zero.

## Insight construction

Each observation contains a topic, calculated evidence and a follow-up question.
The wording reports supplied records and asks what needs corroboration. There
are no good/bad labels, risk thresholds, behavioral diagnoses or suggested
lending outcomes. Unknowns stay visible rather than being filled with model
estimates. Professional notes are exported separately from these observations.

## Planned scenario methodology

Expert-controlled scenarios are planned functionality. A scenario must use
an explicit historical baseline and professional-supplied assumptions, with
formulas, periods, units and denominators visible. For example, multiplying
baseline external inflows by an expert-entered factor is a hypothetical
calculation for that same period, not a forecast. Retain missing values and
coverage limitations; a scenario does not establish statement completeness.
Keep hypothetical results separate from recorded metrics and professional
notes, and do not interpret simulated net flow as profit or repayment capacity.

## Traceability limits

The SHA-256 covers the exact uploaded CSV bytes, including ignored columns.
Exports also include the calculation version and export time. This supports
matching reports to an input file but does not authenticate a statement,
establish chain of custody, prove consent or replace an institutional audit
trail. The reviewer name is self-entered and is not an electronic signature.
