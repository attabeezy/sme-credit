# Release verification

## Analyst workspace verification — 2026-10-23

`uv run python -m unittest discover -s tests -v`: **29 tests passed** after
the six-view UI update. Additional checks cover calendar chart buckets and
decimal totals, transfer exclusion, ledger filters and reset, navigation through
all six views, note retention across navigation, clearing on business/input
changes, unknown counterparties, zero flows and tied or missing balances.
The existing calculation and export checks continue to pass.

The local fabricated demonstration was visually inspected in a browser at
desktop width and a 420-pixel viewport. Overview cards stack without horizontal
page overflow at the narrow width; monthly flows and account balance points
rendered in the browser. These are implementation checks, not a professional
usability study or hosted-deployment validation. The earlier release results
below remain historical records.

Date: 2026-10-19.

## uv environment rebuild

The copied environment inherited Anaconda's system packages and had an editable
installation pointing to the previous project folder. It was replaced with an
isolated uv environment using standalone Python 3.13.14, Streamlit 1.54.0 and
pandas 2.3.3. `uv.lock` records the complete dependency graph; `.python-version`
selects the Python 3.13 development series.

All third-party dependencies resolve inside the new `.venv`, user site packages
are disabled, and the editable installation points to this repository.
`uv pip check` passed. The CLI produced valid HTML and JSON evidence from the
fabricated sample in a temporary directory. The full 25-test suite, including
both dashboard checks, passed using `uv run --locked python -m unittest discover
-s tests -v`. The CI workflow now uses uv and locked installs on Python 3.11/3.13.
The first dashboard startup exceeded AppTest's 30-second timeout; a subsequent
full run passed in 8.98 seconds without changing the timeout. The extracted ZIP's
full suite also passed in 10.45 seconds.
The uv-based [GitHub CI run](https://github.com/attabeezy/sme-credit/actions/runs/39260278411)
passed on 2026-10-19 for commit `e2e0276`. Both Python 3.11 and 3.13 jobs
successfully installed with `uv sync --locked` and ran the full test suite.

## Original starter verification

Original environment: Windows, Python 3.13.5, Streamlit 1.54.0, pandas 2.3.3.
`requirements-tested.txt` preserves its direct pins; `uv.lock` is now the full
dependency lock. The original checks below used the inherited local environment.

## New application

`python -m unittest discover -s tests -v`: **25 tests passed**, including two
Streamlit AppTest checks. The suite verifies numerical totals, transfer
exclusion, two-window boundaries, missing values, zero denominators, business
isolation, validation errors, escaping and notes reset on business changes.

An editable installation succeeded in a new local virtual environment using
the machine's existing dependency packages. Its installed `sme-insight` console
command successfully generated the fabricated HTML and JSON examples.

The archive verifier also runs the same suite from a temporary extracted copy
so the new app is checked independently of the original source locations.
This does not simulate an authenticated hosted deployment or real statement
ingestion. AppTest covers the default demo and upload mode before file selection;
CSV validation itself is exercised directly by the calculation suite.

## Original reference snapshots

- 108 source/supporting files: 29 from `seqcredit-model` and 79 from
  `seqcredit-model-real`.
- All unchanged copies matched the original local bytes and SHA-256 hashes.
- 16 notebook snapshots retained the original code cells exactly and removed
  executed outputs, metadata, execution counts and non-code cells.
- All 61 archived Python files passed an AST syntax parse.
- 347 source-linked feature/assignment entries are indexed in the feature CSV.
- No matches were found for the checked AWS access-key, Databricks token and
  private-key signatures. This targeted check is not a comprehensive secret audit.

The archived research/model test suites were not executed; their dependencies,
data availability and behavior are separate from the new analytical starter.
No real-data benchmark reproduction or professional user evaluation was performed.

## Archive

`scripts/package_release.py` checks reference snapshot hashes, applies an
explicit file allowlist, creates an internal manifest and verifies ZIP CRC and
every entry's bytes. It writes a sibling archive SHA-256 file.

`scripts/verify_release.py` independently checks that manifest and checksum,
asserts the absence of runtime/model/upload directories, checks notebook output
stripping, extracts the ZIP and runs the new application's test suite.

```powershell
uv run --locked python scripts/package_release.py
uv run --locked python scripts/verify_release.py
```
