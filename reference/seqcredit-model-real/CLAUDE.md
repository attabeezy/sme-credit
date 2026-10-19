# CLAUDE.md

This file gives repository-specific guidance for Claude Code and similar coding agents.

## Branch Context

The current branch is `real-data`. The repository still contains the full synthetic benchmark stack, plus a Databricks-oriented real-data pipeline. Keep docs and code comments faithful to the branch as checked out.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
pip install -e .
```

Editable install is required because the package is imported as `seqcredit_model`.

## Testing

```bash
uv run pytest
```

`tests/` uses small synthetic fixtures (`tests/conftest.py`) and never touches checked-in `data/`. `real_data_pipeline.py` tests spin up a local Spark session, which needs a JDK Spark's launcher can actually use — see `tests/conftest.py` for the JAVA_HOME override this machine requires. CLI orchestration scripts (`run_cv_benchmark.py`, `run_ablation_study.py`, `run_hyperparameter_tuning.py`, `run_full_benchmark.py`, `compute_bootstrap_ci.py`, `build_poster.py`) only get lightweight smoke coverage — real runs are too slow (~75 min for the CV benchmark) or depend on real trained models/data to be meaningful to unit-test.

## Where To Run Things

### Local synthetic workflow

```bash
python -m seqcredit_model.synthesize
python -m seqcredit_model.pipeline
jupyter notebook notebooks/model.ipynb
```

Additional local scripts:

```bash
python -m seqcredit_model.run_cv_benchmark
python -m seqcredit_model.run_ablation_study
python -m seqcredit_model.run_hyperparameter_tuning
python -m seqcredit_model.run_full_benchmark
python -m seqcredit_model.compute_bootstrap_ci
python -m seqcredit_model.reset --data --models --yes
```

### Databricks real-data workflow

Real-data processing is centered on `src/seqcredit_model/real_data_pipeline.py`.

Public API:

```python
from seqcredit_model.real_data_pipeline import build_pipeline
```

Typical notebook usage:

```python
df = spark.sql("SELECT * FROM melodatabricks616.default.yara_dump_table")
build_pipeline(df, output_dir=None, min_followup_days=60)
```

Do not describe this branch as “local synthetic only”.

## Core Code Surface

### Package exports

`seqcredit_model.__init__` exports:

- `TemporalTransactionFeatureEngineer`
- `CalibratedMoMoDataGenerator`
- `CreditRiskDataLoader`
- `LogisticRegressionModel`
- `XGBoostModel`
- `RandomForestModel`
- `LightGBMModel`
- `LSTMModel`
- `GRUModel`
- `HybridLSTMModel`
- `HybridGRUModel`
- `ModelEvaluator`

### Additional model classes present in `credit_model.py`

- `TransformerModel`
- `HybridTransformerModel`

For current benchmark results and research direction, refer to `docs/research.md` instead of duplicating metrics in operational docs.

## Runtime Path Behavior

`config.py` supports repo-local defaults plus runtime overrides:

- `SEQCREDIT_DATA_DIR`
- `SEQCREDIT_LSTM_CACHE_FILE`
- `SEQCREDIT_RAW_SEQ_FILE`
- `SEQCREDIT_USER_FEATURES_FILE`
- `SEQCREDIT_USER_LABELS_FILE`

These are important for Databricks notebooks and ephemeral runs.

## Data / Target Conventions

- `credit_risk_label = -1`: non-borrower
- `credit_risk_label = 0`: good
- `credit_risk_label = 1`: late / risky
- `credit_risk_label = 2`: default

Synthetic model targets:

- `y_default`: `credit_risk_label == 2`
- `y_bad`: `credit_risk_label in {1, 2}`

Split rule:

- call `prepare_static_splits()` before `load_sequences()`

## Documentation Maintenance

Keep hardcoded benchmark facts and research conclusions in `docs/research.md`.
Keep README and PROJECT focused on setup, workflows, code surface, and data conventions.

When result artifacts or notebook result sources change, update `docs/research.md` first:

- `data/cv_results_y_default.csv`
- `data/cv_results_y_bad.csv`
- `data/ablation_features.csv`
- `data/tuning_results.csv`
- `data/significance_tests.csv`
- `data/cv_manifest.json`

`docs/DATACARD.md` should stay synthetic-dataset-focused. Do not duplicate metric tables across markdown files.
