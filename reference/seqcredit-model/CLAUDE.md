# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
pip install -e .              # editable install — required for python -m and notebook imports
```

The `pip install -e .` step registers `seqcredit_model` as an importable package via `pyproject.toml`. Source changes take effect immediately (no reinstall needed).

## Running Code

**Main notebook (entry point):**
```bash
jupyter notebook notebooks/model.ipynb
```

**Research analysis notebook (requires models to be trained first):**
```bash
jupyter notebook notebooks/analysis.ipynb
```

**Feature engineering pipeline (rebuild `data/user_features.csv`):**
```bash
python -m seqcredit_model.pipeline
```

**Synthetic data generation (rebuild `data/user_transactions/`):**
```bash
python -m seqcredit_model.synthesize
```

**5-fold CV benchmark (primary evaluation, ~75 min):**
```bash
python src/seqcredit_model/run_cv_benchmark.py
```

**Feature group ablation study (~30 min):**
```bash
python src/seqcredit_model/run_ablation_study.py
```

**Hyperparameter tuning — RF, XGBoost, LightGBM (~45 min):**
```bash
python src/seqcredit_model/run_hyperparameter_tuning.py
```

## Architecture

### Data Flow

```
data/user_transactions/USER_XXXXXX.csv   ← per-user transaction CSVs (raw)
          ↓  TemporalTransactionFeatureEngineer.extract_all_features()
data/user_features.csv                   ← user-level aggregate features
data/user_labels.csv                     ← credit risk labels + loan metadata
          ↓  CreditRiskDataLoader
     train/test splits
          ↓
   LogisticRegressionModel / XGBoostModel / RandomForestModel / LightGBMModel
   LSTMModel / HybridLSTMModel
```

### Core Modules (`src/seqcredit_model/`)

- **`pipeline.py`** — `TemporalTransactionFeatureEngineer` extracts 8 feature categories per transaction row (amount transforms, categorical one-hots, temporal cyclical encodings, balance dynamics, rolling windows, behavioral patterns, risk indicators, and sequence lookbacks). The standalone `build_user_feature_dataset()` function aggregates per-user transaction files into a single `user_features.csv`.

- **`credit_model.py`** — Six model classes sharing a common interface (`fit`, `predict`, `predict_proba`, `cross_validate`):
  - `LogisticRegressionModel` — trained on scaled user-level static features
  - `XGBoostModel` — same static features, with `scale_pos_weight` for class imbalance
  - `RandomForestModel` — sklearn RandomForest with balanced class weights
  - `LightGBMModel` — LightGBM with early stopping support
  - `LSTMModel` — stacked LSTM trained on padded per-transaction sequences
  - `HybridLSTMModel` — combines LSTM sequence features with static user features (early fusion architecture)

  `CreditRiskDataLoader` handles all data loading; **call `prepare_static_splits()` before `load_sequences()`** to ensure train/test user IDs are shared across model types. Sequence data is cached to `data/lstm_sequences.npz` after first load.

  `ModelEvaluator` collects predictions from multiple models and generates comparison tables + plots (ROC, PR curves, confusion matrices, threshold analysis).

- **`synthesize.py`** — `CalibratedMoMoDataGenerator` produces 10,000 per-user CSV files calibrated to real Ghanaian mobile money patterns. Reads `src/synthetic_params.json` for distribution parameters. Five credit archetypes: `non_borrower` (40%), `responsible_borrower` (35%), `occasional_borrower` (15%), `risky_borrower` (8%), `defaulter` (2%). Credit risk labels: `-1` = no loans, `0` = good, `1` = late, `2` = default.

### Key Data Conventions

- Per-user CSVs have columns: `TRANSACTION DATE`, `FROM ACCT`, `FROM NAME`, `FROM NO.`, `TRANS. TYPE`, `AMOUNT`, `FEES`, `E-LEVY`, `BAL BEFORE`, `BAL AFTER`, `TO NO.`, `TO NAME`, `TO ACCT`
- Transaction types: `TRANSFER`, `DEBIT`, `PAYMENT`, `PAYMENT_SEND`, `CASH_OUT`, `CASH_IN`, `ADJUSTMENT`, `CREDIT` (loan disbursement), `LOAN_REPAYMENT`
- Non-borrowers (`credit_risk_label == -1`) are excluded from all model training
- Binary target: default (`credit_risk_label == 2`) = 1, non-default (0 or 1) = 0
- Currency: Ghanaian Cedi (GHS)

## Documentation Maintenance

**Primary results are now in CV files, not model_comparison.csv.**

When `data/cv_results_y_default.csv` or `data/cv_results_y_bad.csv` change (after rerunning CV benchmark):
1. Update `docs/PROJECT.md` — "Current Results" tables
2. Update `README.md` — Results table

When `data/ablation_features.csv` changes:
1. Update `docs/PROJECT.md` — add/update ablation results section

When `data/tuning_results.csv` changes:
1. Update `docs/PROJECT.md` — note tuned model scores
