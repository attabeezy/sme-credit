# Feature migration guide: synthetic and real instances

The archive includes **both complete Python source trees**, their tests,
configuration/parameters and notebook code. The real-data branch also contains
its own synthetic path and the existing presentation-app source. This avoids
losing features by selecting only the newer checkout or only its Spark pipeline.

`FEATURE_INVENTORY.csv` is a source-derived index of feature assignments,
dictionary keys, named aggregations and Spark expressions, with source path,
line and excerpt. It includes intermediate columns and dynamic feature-name
templates; it is not an assertion that every indexed feature reaches every
model or that all templates expand to the same schema. Inspect the cited
function and downstream selection before migration. Notebook-only calculations
remain available in `reference/*/notebook_source/` and are not exhaustively
enumerated in that Python-module index.

## Where to look

| Feature area | Synthetic instance | Real-data Spark workflow | New starter |
|---|---|---|---|
| Amount distribution | `pipeline.py`: volume, mean/median/std/min/max, CV | `real_data_pipeline.py`: outgoing distribution; separate incoming aggregates | Directional totals and monthly flows; richer distributions can be migrated |
| Transaction mix | Transfer, debit, cash-out, payment | Transfer, cash-out, payment, airtime/data, betting, FSI | Explicit supplied business categories; no inferred interpretation |
| Timing | Exact inter-transaction gaps, night/weekend/early morning; rolling windows in transaction enrichment | Night/weekend/early morning shares and approximate pace from span/count | Activity days and equal-length recent windows |
| Balances | Before/after balance fields, volatility, low-balance counts; rolling balance summaries | Raw real schema lacks equivalent balance observations; some compatibility columns are zero placeholders | Optional post-transaction account observations; missing stays missing |
| Fees and levies | Fees, e-levy, fee frequency and averages | No equivalent fee summaries in the inspected Spark aggregate function | Not in the initial contract; extend explicitly if required |
| Counterparties | Recipient diversity, most frequent recipient, repeated/self-transfer indicators | Distinct recipients and incoming senders; recipient count concentration | Amount-weighted inflow concentration and known-ID coverage |
| Cash flow direction | Legacy transaction-type semantics; not interchangeable with a bank's signed movement | Incoming/outgoing defined by customer party/account roles; net flow and ratio | Explicit in/out and internal-transfer categories |
| Loan history | Loader engineers loan volume/share, first-loan position, balance-at-loan features | Prior disbursement, principal/interest repayment and penalty counts/amounts; pre-index cutoff | Supplied financing/debt categories; no inferred default labels or eligibility |
| Sequence features | Last-N rolling amounts/types, time windows, transaction-change indicators | Spark sequence builder with real-specific schema | Recent comparisons; richer ordered descriptions available from legacy app/source |
| Existing presentation app | Not part of this original instance | `app/src/seqcredit_mvp/`: slopes, recent ratios, explainability, scenarios, reports | New evidence workflow; no old scores or recommended terms imported |

Primary source entry points:

- Synthetic: `reference/seqcredit-model/src/seqcredit_model/pipeline.py`,
  especially `extract_all_features()` and `create_user_level_summary()`;
  `credit_model.py::_engineer_loan_features()` and sequence column selection.
- Real: `reference/seqcredit-model-real/src/seqcredit_model/real_data_pipeline.py`,
  especially `_categorize_txtype()`, `engineer_features()` and
  `build_sequences_spark()`; also inspect the branch's `pipeline.py` and loader.
- Existing presentation app: `reference/seqcredit-model-real/app/src/seqcredit_mvp/`,
  especially `features.py`, `explainability.py`, `scenarios.py` and `reports.py`.

## Names that do not mean the same thing

- `pct_night_txns`: synthetic summary counts hours >=22; Spark counts >=22 OR <6.
  Both expose an early-morning metric, so blindly combining them can double count.
- `avg_hours_between_txns`: synthetic summary averages actual timestamp gaps;
  Spark approximates using span ×24 / (outgoing count +1), with span spanning
  incoming and outgoing anchors. These are not equivalent measurements.
- `recipient_concentration`: synthetic summary uses most frequent recipient
  count / transaction count; Spark uses max recipient count / (outgoing count +1).
  The new app uses **amount share of identified external inflows**. Labels must
  state both the direction and denominator.
- `cv_transaction_amount`: synthetic summary divides std by mean with a
  zero-mean guard; Spark divides by mean +1. Do not compare them as identical.
- `transactions_per_day`: synthetic summary uses count / max(span days,1);
  Spark uses outgoing count / (span days +1). The new app's coverage uses an
  inclusive calendar-day count and does not claim verified account age.
- The real pipeline writes zeros for `loan_timing_in_sequence`,
  `avg_balance_at_loan`, `min_balance_at_loan`, and
  `balance_to_loan_ratio_at_disbursement` to satisfy a legacy interface.
  These are **unavailable measurements**, not observed zero balances.
- The synthetic enrichment includes a heuristic `risk_score` composite. It is
  historical source only; do not expose or relabel it as validated lending insight.

## Adaptation priorities

1. Preserve a neutral observation for each reusable feature, its source fields,
   direction, time window, units, denominator and missing-value behavior.
2. Bring in useful timing, amount and counterparty descriptions with explicit
   definitions and human-readable evidence. Use pseudonyms, not personal names.
3. Add fee/balance features only when those source fields are present. Leave
   missing measurements unavailable; avoid the old zero-placeholder convention.
4. Validate business meaning with a professional. A transaction category such
   as night activity, betting or cash-out must not become an automatic judgment
   about character, business viability or eligibility.
5. Keep temporal-cutoff logic when evaluating historical cases, but remove
   outcome-label dependencies from a current analytical upload workflow.
6. Test migrated definitions against hand-calculated fixtures before showing
   them in the app. The starter has not yet migrated every archived feature.
