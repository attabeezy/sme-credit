# AGENTS.md

Guidance for coding agents working in this repository.

## Branch Reality

The current branch is `real-data`, but the repo still contains the full local synthetic benchmark pipeline. Document and edit against the current codebase, not against older synthetic-only docs or paper drafts.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
pip install -e .
```

`pip install -e .` is required for `python -m seqcredit_model.*` commands and notebook imports.

## Main Workflows

### Synthetic benchmark workflow

```bash
python -m seqcredit_model.synthesize
python -m seqcredit_model.pipeline
jupyter notebook notebooks/model.ipynb
```

Optional synthetic evaluation scripts:

```bash
python -m seqcredit_model.run_cv_benchmark
python -m seqcredit_model.run_ablation_study
python -m seqcredit_model.run_hyperparameter_tuning
python -m seqcredit_model.run_full_benchmark
```

### Real-data workflow

The Databricks-oriented pipeline lives in `src/seqcredit_model/real_data_pipeline.py`. Its public entrypoint is:

```python
from seqcredit_model.real_data_pipeline import build_pipeline
```

Use it from a Spark notebook, for example:

```python
df = spark.sql("SELECT * FROM melodatabricks616.default.yara_dump_table")
build_pipeline(df, output_dir=None, min_followup_days=60)
```

Do not assume real-data experiments are reproducible locally from this repo alone.

## Core Modules

- `config.py`
  Central path constants plus runtime override helpers for data, labels, and sequence cache files.
- `synthesize.py`
  `CalibratedMoMoDataGenerator` for synthetic transaction generation.
- `pipeline.py`
  `TemporalTransactionFeatureEngineer` plus the synthetic user-feature build path.
- `credit_model.py`
  `CreditRiskDataLoader`, metric helpers, evaluator, and all model classes.
- `real_data_pipeline.py`
  Spark feature/label pipeline for the Telecel workflow.

## Models In Code

Exported package models:

- `LogisticRegressionModel`
- `XGBoostModel`
- `RandomForestModel`
- `LightGBMModel`
- `LSTMModel`
- `GRUModel`
- `HybridLSTMModel`
- `HybridGRUModel`

Additional classes also exist in `credit_model.py`:

- `TransformerModel`
- `HybridTransformerModel`

For current benchmark results and research direction, refer to `docs/research.md` instead of duplicating metrics in operational docs.

## Data Conventions

- Synthetic raw transactions: `data/user_transactions/USER_XXXXXX.csv`
- Synthetic labels: `data/user_labels.csv`
- Synthetic user features: `data/user_features.csv`
- Sequence cache: `data/lstm_sequences.npz`
- Raw real-data sequence cache path: `RAW_SEQ_FILE` in `config.py`

Target conventions:

- `credit_risk_label = -1`: non-borrower
- `credit_risk_label = 0`: good
- `credit_risk_label = 1`: late / risky
- `credit_risk_label = 2`: default

Training conventions in the synthetic pipeline:

- non-borrowers are excluded
- `y_default`: `label == 2`
- `y_bad`: `label in {1, 2}`

## Important Patterns

### Split order

Call `prepare_static_splits()` before `load_sequences()` so static and sequential data share the same user split.

### Runtime path overrides

`config.py` supports runtime overrides through:

- `SEQCREDIT_DATA_DIR`
- `SEQCREDIT_LSTM_CACHE_FILE`
- `SEQCREDIT_RAW_SEQ_FILE`
- `SEQCREDIT_USER_FEATURES_FILE`
- `SEQCREDIT_USER_LABELS_FILE`
- `SEQCREDIT_EPHEMERAL`

These matter for Databricks and temporary benchmark runs.

### Cleanup

Use the reset utility instead of manual ad hoc deletion:

```bash
python -m seqcredit_model.reset
python -m seqcredit_model.reset --data --models --yes
python -m seqcredit_model.reset --data-full --yes
```

## Documentation Rules

When updating docs:

- keep hardcoded benchmark facts and research conclusions in `docs/research.md`
- keep `README.md` and `docs/PROJECT.md` focused on setup, workflows, code surface, and data conventions
- keep `README.md`, `docs/PROJECT.md`, `AGENTS.md`, and `CLAUDE.md` aligned
- do not duplicate metric tables across markdown files

## Documentation Sync Points

When result artifacts or notebook result sources change, update `docs/research.md` first:

- `data/cv_results_y_default.csv`
- `data/cv_results_y_bad.csv`
- `data/ablation_features.csv`
- `data/tuning_results.csv`
- `data/significance_tests.csv`
- `data/cv_manifest.json`
