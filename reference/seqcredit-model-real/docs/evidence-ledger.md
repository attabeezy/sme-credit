# Real-Data Evidence Ledger

**Audit opened:** 2026-08-27  
**Audit scope:** observation window, index-loan construction, outcome labels, and
binary benchmark targets  
**Repository/branch:** `seqcredit-model-real`, `real-data`  
**Current repository commit:** `824be2a1ccd458abf758da962f89acf1538ec4a4`

This ledger separates facts recoverable from preserved executable evidence from
claims that remain unresolved. It must be updated before any manuscript table or
method description is frozen.

## Recovery status

| Item | Status | Recovered definition or evidence | Primary provenance |
|---|---|---|---|
| Supervisor permission | Confirmed | The supervisor has confirmed permission to proceed with the submission. | Author confirmation, 2026-08-27 |
| Raw table | Verified | `melodatabricks616.default.yara_dump_table`, recorded as 374,295,424 rows and 12 columns. | Analysis Notebooks A/B, raw-table load and executed output |
| Index loan | Verified | The borrower's most recent qualifying `Loan Payment Via API` disbursement from lender `E7C89F8C4A27F173` to a customer. | `real_data_pipeline.py`, `_derive_loan_cutoffs()` |
| Eligibility follow-up | Verified | Retain a borrower only when `last_loan_ts <= global_max_ts - 60 days`. The global maximum is computed after parsing the complete raw table. | `real_data_pipeline.py`, `_derive_loan_cutoffs()`; pipeline change commit `9b9982f4e4faf0c10a30a4ffbb5b178469f9b220` |
| Follow-up interpretation | Verified | Sixty days is a minimum eligibility threshold, not a fixed label horizon. Outcomes are searched strictly after the index loan through the available end of the table, so follow-up length varies by borrower and is at least 60 days. | `real_data_pipeline.py`, `_derive_loan_cutoffs()` and `derive_labels()` |
| Aggregate feature window | Verified | All available transactions strictly before the index loan; no fixed day-based lookback is imposed. | `real_data_pipeline.py`, `engineer_features()` |
| Sequence feature window | Verified | The latest 100 transactions strictly before the index loan, padded to 100 steps. | `real_data_pipeline.py`, `build_sequences_spark()` |
| Good (`0`) | Verified | At least one principal or interest repayment strictly after the index loan and no penalty strictly after it. | `real_data_pipeline.py`, `derive_labels()` |
| Risky/late (`1`) | Verified | At least one principal or interest repayment and at least one penalty strictly after the index loan. | `real_data_pipeline.py`, `derive_labels()` |
| Default (`2`) | Verified as an operational proxy | No principal or interest repayment event strictly after the index loan. This is not a contract-level default definition and should be called an observed no-repayment proxy unless the provider confirms otherwise. | `real_data_pipeline.py`, `derive_labels()` |
| `y_default` | Verified | `1` exactly when `credit_risk_label == 2`; labels `0` and `1` are negative. | `credit_model.py`, `CreditRiskDataLoader`; `run_cv_benchmark.py` |
| `y_bad` | Verified | `1` when `credit_risk_label` is `1` or `2`; label `0` is negative. | `run_cv_benchmark.py` |
| Executed 60-day cohort | Verified | 149,667 eligible borrowers: 51,105 good, 92,392 risky/late, and 6,170 default. The feature/label merge retained 149,204 users. | Analysis Notebook B cells 11-12 and Analysis Notebook A cell 10, preserved outputs; Databricks output sync commit `4d44763f82bd8bb308169885613d87cd7eca57b1` |
| Exact raw observation window | Not fully recovered | The surviving raw-table export contains timestamps from 2025-09-01 00:17:19 through 2026-02-28 23:26:05. This proves the source contains at least those timestamps and contradicts the old `Sep-Nov 2025 (~90 days)` description. It does not independently prove the complete table's exact minimum and maximum timestamps. | `notebooks/Analysis_Notebook_A.csv`, 8,466 rows, added in commit `d6c35fbfe2a843d26f8392b08af0a6177b4c1f98` |

## Observation-window finding

The notebook EDA cell labelled `earliest` and `latest` cannot establish the
chronological bounds. It applies Spark `min` and `max` directly to the raw
Oracle-format string `DD-MON-YY HH.MI.SS.FFFFFFFFF`. Its preserved values,
`01-DEC-25 00.00.00.000000000` and `31-OCT-25 23.59.59.000000000`, are
lexicographic extrema. The fact that the displayed "earliest" is later than the
displayed "latest" chronologically exposes the error.

The 8,466-row result exported from the same raw-table notebook contains:

| Month | Rows in surviving export |
|---|---:|
| 2025-09 | 2,425 |
| 2025-10 | 2,147 |
| 2025-11 | 1,708 |
| 2025-12 | 1,122 |
| 2026-01 | 566 |
| 2026-02 | 498 |

It includes 74 records on 2025-09-01 and 28 on 2026-02-28. Therefore the old
90-day manuscript claim is contradicted by surviving direct data evidence and
must not be repeated.

### Exact query required if any Spark table copy is restored

```python
df_ts = rdp._parse_timestamp(df)
df_ts.select(
    F.min("ts").alias("observation_start"),
    F.max("ts").alias("observation_end"),
    F.sum(F.col("ts").isNull().cast("long")).alias("unparsed_timestamp_rows"),
).show(truncate=False)
```

Until this query can be run against the complete table or equivalent preserved
output is found, report the source as containing **at least 2025-09-01 through
2026-02-28**, not as an exact 90-day window.

## Interpretation constraints

1. Repayment and penalty rows are not linked to a loan identifier in the
   implemented rule. The method assumes post-index events belong to the index
   loan cycle.
2. `default` means no observed principal or interest repayment after the index
   loan. It does not encode days-past-due, contractual maturity, charge-off, or
   lender adjudication.
3. `risky/late` is penalty-observed-and-repaid. The code does not calculate a
   lateness duration or apply a 31-60 day rule to real-data labels.
4. The 60-day threshold was chosen after an exploratory lifecycle analysis:
   penalty timing p10=31, p50=55, mean=63.72 days. That analysis used first
   disbursement and first repayment/penalty per user and motivates the threshold;
   it does not redefine the production label rule based on the most recent loan.

## Benchmark evidence freeze

### Evaluation population and protocol

The matched feature/label cohort contains 149,204 users. The benchmark does not
run five-fold cross-validation over all 149,204 users. `CreditRiskDataLoader`
first creates a stratified 80/20 split using seed 42. `run_cv_benchmark.main()`
then runs five-fold stratified CV only on the 119,363-user development portion;
the reserved 29,841-user test portion is not used in the reported benchmark.

Notebook B records a development-split prevalence of 0.0412 for `y_default` and
0.6591 for `y_bad`. All six model families use aligned user IDs on this same
development split.

Static scaling is fitted inside each CV fold. Sequence normalization is fitted
once on the 119,363-user development split before model folds, so evaluation
fold feature distributions influence that transform. XGBoost's class ratio is
also computed from the complete development target before fold fitting. More
importantly, recurrent training passes each evaluation fold to early stopping
and then scores the selected model on that same fold. This outcome-guided model
selection can bias recurrent estimates upward. The archived recurrent results
are descriptive and potentially optimistic, not unbiased prospective estimates.

The executed benchmark used fixed repository defaults rather than a preserved
nested tuning procedure. LSTM and GRU training used at most 30 epochs, batch
size 256, early-stopping patience 7, ordinary dropout 0.4, recurrent dropout
zero, and class weights computed from each training fold. The preserved
environment records Python 3.12, Keras 3.14.1, and PyTorch 2.12; Keras explicitly
selected the PyTorch backend.

### Canonical benchmark: Analysis Notebook B

**Status:** canonical and usable with caveats  
**Notebook cells:** 13 (execution summary), 14 (displayed result tables)  
**Current notebook blob:** `04939f84a464e0fbe3a81d4c31b99efe78e2fef4`  
**Last notebook commit:** `e280bcb606868254bbf448cc5741e6020d24ab31`

#### `y_default`

| Model | AUC-ROC | AUC-PR | F1 | Brier | ECE |
|---|---:|---:|---:|---:|---:|
| GRU | 0.7517 | 0.1152 | 0.1462 | 0.2083 | 0.3673 |
| LSTM | 0.7418 | 0.1034 | 0.1430 | 0.2094 | 0.3657 |
| RandomForest | 0.7244 | 0.0993 | 0.1559 | 0.1484 | 0.2981 |
| XGBoost | 0.7211 | 0.1003 | 0.1509 | 0.1622 | 0.2987 |
| LightGBM | 0.7193 | 0.1006 | 0.1503 | 0.1627 | 0.3006 |
| LogisticRegression | 0.7058 | 0.0904 | 0.1308 | 0.2205 | 0.3999 |

The canonical discrimination difference is GRU 0.7517 minus the strongest
static AUC-ROC, RandomForest 0.7244: **+0.0273 AUC-ROC**. RandomForest has the lowest
Brier score (0.1484) and ECE (0.2981), so the sequential discrimination gain is
paired with substantially worse uncalibrated probability quality.

#### `y_bad`

| Model | AUC-ROC | AUC-PR | F1 | Brier | ECE |
|---|---:|---:|---:|---:|---:|
| GRU | 0.7148 | 0.8150 | 0.7232 | 0.2124 | 0.1261 |
| LSTM | 0.7132 | 0.8134 | 0.7181 | 0.2160 | 0.1380 |
| XGBoost | 0.7068 | 0.8141 | 0.7022 | 0.2168 | 0.1318 |
| LightGBM | 0.7063 | 0.8134 | 0.7014 | 0.2169 | 0.1318 |
| RandomForest | 0.6980 | 0.8090 | 0.6947 | 0.2182 | 0.1314 |
| LogisticRegression | 0.6876 | 0.7995 | 0.6824 | 0.2245 | 0.1434 |

For `y_bad`, GRU's AUC-ROC advantage over the strongest static model is only
0.0080. GRU also has the lowest recorded Brier and ECE, so the strict-default
calibration trade-off must not be generalized to this target.

### Robustness rerun: Analysis Notebook C

**Status:** benchmark cell usable as a supporting rerun only  
**Notebook cell:** 8  
**Current notebook blob:** `03fbb43afd271e3141dc5393edaeab923a864acd`  
**Last notebook commit:** `d3ab1a7e808fad98f955d912605c3ab086b44c9f`

Notebook C cell 8 records the following AUC-ROC values:

| Model | `y_default` | `y_bad` |
|---|---:|---:|
| GRU | 0.7530 | 0.7144 |
| LSTM | 0.7422 | 0.7096 |
| XGBoost | 0.7217 | 0.7058 |
| RandomForest | 0.7213 | 0.6966 |
| LightGBM | 0.7202 | 0.7055 |
| LogisticRegression | 0.7053 | 0.6857 |

The strict-default ordering and approximate effect size reproduce. However,
Notebook C cell 9 subsequently reads different, stale CSV values (for example,
GRU 0.7565 rather than 0.7530), and cells 11-12 run ablation on a 10,000-user
synthetic dataset. Use cell 8 only; do not cite cells 9-12 as the rerun's
real-data results.

### Static feature-group ablation: Analysis Notebook A

**Status:** usable as a separate RandomForest analysis  
**Notebook cells:** 13-15  
**Current notebook blob:** `9a5a946ccd14b69e32f48dab97cccd815297bea8`  
**Last notebook commit:** `d3ab1a7e808fad98f955d912605c3ab086b44c9f`

Notebook A selects RandomForest because it has the lowest raw Brier loss and ECE on `y_default`, and
reruns a 0.7244 all-feature baseline on the same 119,363-user development
population. Its valid drop-one-group table is:

| Dropped group | Features left | AUC-ROC | Delta | Brier | ECE |
|---|---:|---:|---:|---:|---:|
| `txn_type_mix` | 44 | 0.717167 | -0.007211 | 0.151800 | 0.303113 |
| `amount_stats` | 40 | 0.719217 | -0.005161 | 0.151288 | 0.303318 |
| `activity_intensity` | 44 | 0.723101 | -0.001277 | 0.148983 | 0.299101 |
| `behavioural_diversity` | 44 | 0.723889 | -0.000489 | 0.148498 | 0.296644 |
| `loan_history` | 38 | 0.724197 | -0.000180 | 0.145401 | 0.290541 |
| `temporal_patterns` | 43 | 0.724402 | +0.000024 | 0.148361 | 0.297696 |

The `balance_dynamics` and `fee_behaviour` groups had no matching real-data
columns and were skipped. One declared `txn_type_mix` feature, `pct_debits`, was
also absent. Drop-one deltas are conditional, non-additive perturbations; they
must not be summed or interpreted as causal shares of model performance.

### Rejected local result artifacts

The tracked `data/cv_results_y_default.csv` and `data/cv_results_y_bad.csv` are
not valid fold-level evidence:

- every model repeats exactly the same AUC-ROC, AUC-PR, and F1 value in all five
  nominal folds;
- their means differ from Notebook B and from Notebook C cell 8;
- they correspond to the stale values displayed by Notebook C cell 9.

The tracked significance table has 40 rows but only 32 unique
comparison/target/metric/value combinations. Eight comparisons are duplicated.
The out-of-fold prediction archive required for independent recomputation is not
present locally. Consequently, significance and confidence-interval claims are
not frozen as publishable evidence.

## Current confidence assessment

- **Outcome and target definitions:** ready to use with the operational-proxy
  caveats above.
- **Cohort construction and leakage boundary:** ready to use, provided the
  variable follow-up horizon is described accurately.
- **Notebook B descriptive benchmark table:** share with caveats about the
  development-only CV population and preprocessing leakage.
- **Notebook C:** cell 8 only, as a supporting rerun.
- **Notebook A ablation:** usable as conditional static-model diagnostics; not
  causal feature importance.
- **Significance, confidence intervals, and tracked fold CSVs:** not verified
  and not ready to share.
- **Exact observation start/end:** needs revision before an exact range or
  duration is published. The 90-day claim is rejected by preserved evidence.
