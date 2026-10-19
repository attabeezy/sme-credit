# AGENTS.md

Guidance for agentic coding agents working in this repository.

## Setup

```bash
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt
pip install -e .              # editable install — required for python -m and notebook imports
```

## Running Code

**Main notebook (entry point):**
```bash
jupyter notebook notebooks/model.ipynb
```

**Full pipeline (generates transactions, labels, and features):**
```bash
# Step 1: Generate synthetic transaction data + labels
python -m seqcredit_model.synthesize

# Step 2: Build user-level features from transactions
python -m seqcredit_model.pipeline

# Step 3: Run the modeling notebook
jupyter notebook notebooks/model.ipynb
```

**Incremental updates:**
- Rebuild only features: `python -m seqcredit_model.pipeline`
- Rebuild only transactions (regenerates both transactions and labels): `python -m seqcredit_model.synthesize`

## Lint & Typecheck

```bash
# Linting and formatting
ruff check src/
ruff format src/

# Type checking
mypy src/ --ignore-missing-imports
```

## Tests

No test suite exists.

## Code Style

### Imports

Organize imports: stdlib → third-party → local. Use try/except for local imports:

```python
from pathlib import Path
from typing import Tuple, Dict, List, Optional

import numpy as np
import pandas as pd

try:
    from seqcredit_model.config import USER_FEATURES_FILE
except ModuleNotFoundError:
    from config import USER_FEATURES_FILE
```

### Type Hints

Required for public functions. Use standard library types and numpy/pandas:

```python
def load_static_data(self) -> Tuple[pd.DataFrame, pd.Series]:
    ...

def predict_proba(self, X) -> np.ndarray:
    ...

def _compute_class_weights(y: np.ndarray) -> Dict[int, float]:
    ...
```

### Docstrings

Use triple-quoted Google-style docstrings:

```python
def extract_all_features(self, df, windows=[3, 7, 14, 30]):
    """
    Extract complete feature set from transaction sequence.

    Args:
        df: DataFrame with columns [TRANSACTION DATE, AMOUNT, TRANS. TYPE,
            BAL BEFORE, BAL AFTER, etc.]
        windows: List of rolling window sizes (in days)

    Returns:
        DataFrame with engineered features
    """
    ...
```

### Naming Conventions

- **Functions/variables**: `snake_case` (e.g., `load_static_data`, `train_indices`)
- **Classes**: `PascalCase` (e.g., `CreditRiskDataLoader`, `LSTMModel`)
- **Constants**: `UPPER_CASE` (e.g., `RANDOM_SEED`, `LSTM_FEATURE_COLUMNS`)
- **Private methods**: Prefix with underscore (e.g., `_engineer_loan_features`)

### Module Structure

Define constants at top, then classes, then standalone functions:

```python
RANDOM_SEED = 42
LSTM_FEATURE_COLUMNS = [...]

class MyClass:
    ...

def standalone_function():
    ...

if __name__ == "__main__":
    main()
```

### Error Handling

Use try/except with specific exceptions. Print warnings for recoverable errors:

```python
try:
    df_user = pd.read_csv(filepath)
except Exception as e:
    print(f"  [SKIP] {user_id}: could not read file ({e})")
    continue
```

### Logging

Currently uses `print()` for output. Continue that pattern for progress messages:

```python
print(f"Processed {i+1}/{total} users...")
```

### Comments

Minimal comments. Prefer self-documenting code. Comment "why", not "what":

```python
# Good: explains rationale
# Use pre-padding so recent transactions are at the end for LSTM
X_train_seq = pad_sequences(train_sequences, padding='pre')

# Bad: states the obvious
# Loop through users
for user_id in user_ids:
    ...
```

## Architecture

### Data Flow

```
data/user_transactions/USER_XXXXXX.csv   ← per-user transaction CSVs
          ↓  TemporalTransactionFeatureEngineer.extract_all_features()
data/user_features.csv                    ← user-level aggregate features
data/user_labels.csv                      ← credit risk labels + loan metadata
          ↓  CreditRiskDataLoader
     train/test splits
          ↓
  LogisticRegressionModel / XGBoostModel / RandomForestModel / LightGBMModel
  LSTMModel / HybridLSTMModel
```

### Key Classes

- **`TemporalTransactionFeatureEngineer`** — Extracts 8 feature categories from transactions
- **`CalibratedMoMoDataGenerator`** — Generates synthetic mobile money data with loan behavior
- **`CreditRiskDataLoader`** — Handles data loading, merging, splitting, validation, and loan feature engineering
- **`LogisticRegressionModel`**, **`XGBoostModel`**, **`RandomForestModel`**, **`LightGBMModel`**, **`LSTMModel`**, **`HybridLSTMModel`** — Shared interface: `fit()`, `predict()`, `predict_proba()`, `cross_validate()`, `save()`, `load()`
- **`ModelEvaluator`** — Collects predictions, generates comparison tables/plots

### Credit Archetypes

The `CalibratedMoMoDataGenerator` assigns users to behavioral archetypes:

| Archetype | Weight | Behavior |
|-----------|--------|----------|
| `non_borrower` | 40% | Never takes loans |
| `responsible_borrower` | 35% | Takes loans, always repays on time |
| `occasional_borrower` | 15% | Infrequent loans, variable repayment |
| `risky_borrower` | 8% | Takes loans near limit, sometimes late |
| `defaulter` | 2% | Takes loans, fails to repay |

### Target Conventions

- `credit_risk_label`: `-1` = no loans, `0` = good, `1` = late, `2` = default
- Non-borrowers (`-1`) excluded from training
- Binary target: default (`label==2`) = 1, non-default (0 or 1) = 0
- Currency: Ghanaian Cedi (GHS)

### Transaction Types

`TRANSFER`, `DEBIT`, `PAYMENT`, `PAYMENT_SEND`, `CASH_OUT`, `CASH_IN`, `ADJUSTMENT`, `CREDIT` (loan disbursement), `LOAN_REPAYMENT`

## Key Patterns

### Random Seed

Always use `RANDOM_SEED = 42`. Call `set_random_seeds()` before training:

```python
def set_random_seeds(seed=RANDOM_SEED):
    np.random.seed(seed)
    tf.random.set_seed(seed)
    random.seed(seed)
```

### Data Loader Pattern

**Call `prepare_static_splits()` before `load_sequences()`** to ensure shared train/test user IDs:

```python
loader = CreditRiskDataLoader()
splits = loader.prepare_static_splits()  # Sets train/test user IDs
seq_data = loader.load_sequences()       # Uses same split
```

### Loan Features

The `CreditRiskDataLoader._engineer_loan_features()` method computes 9 loan-specific features from raw transaction CSVs:
- `total_loan_volume`, `avg_loan_amount`, `max_loan_amount`
- `loan_to_total_volume_ratio`, `pct_credit_transactions`
- `loan_timing_in_sequence`
- `avg_balance_at_loan`, `min_balance_at_loan`, `balance_to_loan_ratio_at_disbursement`

These features are not in `user_features.csv` because they depend on CREDIT/LOAN_REPAYMENT transaction types.

### Caching

LSTM sequences are cached to `data/lstm_sequences.npz` after first load. The file is not tracked in git — delete it to force regeneration.

### Model Persistence

All 6 model classes support `save(path)` / `load(path)`. Static models use joblib; Keras models use Keras native format + a companion `.json` for hyperparameters. Use `MODELS_DIR` from `config.py` as the save destination.

## File Locations

```
src/seqcredit_model/          ← Source package
notebooks/                    ← Jupyter notebooks
  model.ipynb          ← Primary modeling notebook (all 6 models)
  analysis.ipynb       ← Research analysis (y_bad, SHAP, surrogate tree, calibration)
  data.ipynb           ← Descriptive statistics
src/
  synthetic_params.json       ← Synthetic data params (preserved)
data/
  user_transactions/          ← Per-user CSVs (gitignored, regenerable)
  user_features.csv           ← Aggregated features
  user_labels.csv             ← User summaries with labels
  cv_results_y_default.csv    ← 5-fold CV results (primary target)
  cv_results_y_bad.csv        ← 5-fold CV results (secondary target)
  ablation_features.csv       ← Feature group ablation results
  tuning_results.csv          ← Hyperparameter tuning results
models/                       ← Persisted trained models (created by model.save())
```

## Documentation Maintenance

**When `data/cv_results_y_default.csv` or `data/cv_results_y_bad.csv` change** (after rerunning CV benchmark):

1. Update `docs/PROJECT.md` — "Current Results" tables
2. Update `README.md` — Results table

**When `data/ablation_features.csv` changes:**

1. Update `docs/PROJECT.md` — add/update ablation results section

**When `data/tuning_results.csv` changes:**

1. Update `docs/PROJECT.md` — note tuned model scores