# Release verification

Date: 2026-10-19.

Environment: Windows, Python 3.13.5, Streamlit 1.54.0, pandas 2.3.3.
`requirements-tested.txt` records the direct dependency versions; this is not
a clean transitive-environment lock. CI is configured for Python 3.11/3.13 but
remote CI execution has not been performed.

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
python scripts/package_release.py
python scripts/verify_release.py
```
