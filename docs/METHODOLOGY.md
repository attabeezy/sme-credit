# Calculation reference

All results concern the selected business and its supplied accounts in one
currency. Monetary sums use exact decimal arithmetic; results are converted
to floats for presentation and export. Amounts are unadjusted nominal values.
No ML, financial scoring, causal inference or hidden classification is used.

## Summary metrics

| Metric | Definition and interpretation |
|---|---|
| Recorded inflows/outflows | Sum amounts for the respective direction, including all categories |
| External inflows/outflows | Same sum after excluding `internal_transfer`; includes financing, owner transfers and unclassified records |
| Net external flow | External inflows minus external outflows; not profit, free cash flow or capacity to repay |
| Inflow/outflow ratio | External inflows / external outflows; unavailable when outflows are zero; not debt-service coverage |
| Observed calendar days | Inclusive days from first through last supplied transaction |
| Days with transactions | Distinct dates appearing in the selected business records, including zero-value records |
| Days without supplied transactions | Observed calendar days minus transaction dates; not verified inactivity |
| Daily recorded inflow CV | Population standard deviation / mean of daily external inflows over the observed span; days without supplied inflows use zero recorded inflow; unavailable when mean is zero |

## Comparison periods

| Metric | Definition and interpretation |
|---|---|
| Recent comparison | Last 30 inclusive calendar days ending on last transaction date versus the preceding 30 days |
| Monthly flows | External-flow sums by calendar month; absent months between endpoints are shown as zero recorded flow |
| Inflow change | `(current - previous) / previous × 100`; withheld unless observed span covers both windows and previous inflows are positive |

## Accounts and balances

| Metric | Definition and interpretation |
|---|---|
| Minimum observed balance | Lowest supplied post-transaction balance in an account; not an intraday or daily minimum |
| Latest observed balance | Balance at the latest timestamp with a supplied balance, not necessarily latest transaction; withheld if multiple records tie at that timestamp |
| Negative balance observations | Count of supplied negative post-transaction balances; not overdraft days |

## Counterparties and concentration

| Metric | Definition and interpretation |
|---|---|
| Counterparty shares | Positive external inflow per known ID / all positive external inflows with known IDs; not share of total sales |
| Identified inflow coverage | Known-counterparty external inflows / all external inflows × 100; unavailable when there are no external inflows |

## Data quality indicators

| Metric | Definition and interpretation |
|---|---|
| Unclassified transactions | Count of transactions with category `other` |
| Missing balance transactions | Count of transactions without a supplied `balance_after` value |

## Coverage gaps

| Field | Definition and interpretation |
|---|---|
| Coverage gaps | Runs of consecutive calendar days inside the observed period on which no record of any kind was supplied (zero-value records and internal transfers count as activity). Each run has an inclusive `start`, `end` and `days`. Up to five runs are listed, longest first, then earliest |
| Longest gap days | Length of the longest run; 0 when every observed day has a supplied record |

All runs, including any beyond the five listed, add up to days without
supplied transactions. A run can
reflect inactivity, a partial export or activity in accounts that were not
supplied; it is not verified inactivity.

## Largest external transactions

| Field | Definition and interpretation |
|---|---|
| Largest transactions | Up to five positive-amount transactions per direction over the observed period, internal transfers excluded. Ordered by amount, largest first; ties keep chronological order, then account and transaction ID |
| Share of external direction | Transaction amount / all external inflows (or outflows) over the observed period × 100 |
| Top-N total (observation) | Sum of the listed transactions in one direction / all external flows in that direction × 100 |

Each row keeps the supplied timestamp, account, category and counterparty
(blank counterparty becomes null). A large transaction is not, by itself,
a one-off event; the category and counterparty are supplied labels.

## Repeated outflow counterparties

| Field | Definition and interpretation |
|---|---|
| Repeated outflow counterparties | Identified counterparties with positive external outflows in two or more calendar months. Internal transfers, zero-value outflows and blank counterparties are excluded |
| Months with outflows / months observed | Distinct calendar months with a qualifying outflow / all calendar months from the first to the last supplied transaction, including months with no records. First and last months may be partial |
| Outflow transactions, total outflows | Count and sum of the qualifying outflows to that counterparty |
| Share of external outflows | Counterparty total / all external outflows × 100; the denominator includes outflows to unidentified counterparties |
| Categories | Distinct supplied categories on those outflows |

Ordered by months with outflows, then total, then counterparty ID. Repetition
in supplied records does not establish a contractual or fixed obligation.

## Notes on interpretation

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

## Traceability

The SHA-256 fingerprint covers the exact uploaded CSV bytes, including ignored columns.
Exports also include the calculation version and export timestamp. This supports
matching reports to an input file but does not authenticate a statement,
establish chain of custody, prove consent or replace an institutional audit trail.
The reviewer name is self-entered and is not an electronic signature.
