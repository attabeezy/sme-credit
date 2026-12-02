# SME Credit

**Transaction evidence for SME and micro-credit professionals.**

Upload transaction records, inspect financial patterns and data limitations,
and export an evidence brief with the professional's own notes. The financial
expert makes the lending decision in their institution's workflow.

This is a standalone project starter, with no dependency on the old SeqCredit
repositories, proprietary data, trained prediction models, or Databricks.
The project also preserves **both original source instances** under `reference/`:
`seqcredit-model/` (synthetic) and `seqcredit-model-real/` (real-data branch,
including its synthetic path and existing presentation-app source). Their
source is retained for feature migration; the new application runs independently.
The default demonstration contains 693 fabricated transactions across three
fabricated businesses and 120 calendar days.

## Start here

Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
Python 3.13 is the development default in `.python-version`; the package
supports Python 3.11 or later. From this directory:

```powershell
uv sync --locked
uv run --locked python -m streamlit run streamlit_app.py
```

These commands also work on macOS/Linux; activation is unnecessary. uv creates
an isolated `.venv` and installs the project and its locked dependencies.
Open the localhost URL printed by Streamlit. The default configuration binds to
`127.0.0.1`; it does not expose the prototype on the local network.
After installation, `./run.ps1` is a Windows launch shortcut.

No API keys or cloud accounts are needed. Package installation needs internet
access; analysis itself runs locally without external service calls.

## What works now

- CSV upload with strict validation; no silently dropped or imputed rows.
- Multiple businesses and accounts, reviewed one business at a time.
- Recorded external inflows, outflows, net flow and monthly breakdowns.
- Two 30-day comparison windows with coverage and denominator checks.
- Counterparty concentration with an explicit known-inflow denominator.
- Transaction category breakdowns and account-level balance observations.
- Evidence-linked observations and questions for the professional.
- Session-only professional notes, kept separate from calculated evidence.
- Printable standalone HTML report, JSON evidence bundle and monthly CSV.
- File fingerprint and calculation version for traceability.
- Six sidebar views: Overview, Cash flows, Counterparties & categories,
  Accounts & transactions, Data quality, and Review & export.
- Interactive daily, Monday-based weekly and monthly external-flow charts,
  ranked counterparties and category charts, and separate account balance points.
- Searchable transaction ledger with account, date, direction, category and
  counterparty filters. Filters affect only the ledger; calculations and exports
  retain the full selected business. Reset restores all supplied records.
- Readable coverage and missing-data cards, with advanced provenance available
  separately. Notes survive navigation; changing the input or business clears
  notes and view filters. The report preview and printable HTML keep evidence,
  review questions and professional notes distinct.

There is no credit score, default prediction, approve/decline output, risk
band, recommended loan amount, or automated claim about repayment capacity.
The starter uses deterministic calculations rather than a trained model or
generative AI. This makes the initial analytical contract easy to verify.

## Use your own file

Choose **Upload transaction CSV** in the sidebar. Start from
[`sample_data/upload_template.csv`](sample_data/upload_template.csv) and read
[`docs/INPUT_SCHEMA.md`](docs/INPUT_SCHEMA.md). Raw provider statements need an
explicit format adapter; PDF/OCR, column mapping and bank connectors are future
work. The supplied format supports one currency per business and separate
`in`/`out` direction with non-negative amounts.

## Offline command-line reports

The uv environment includes the project's CLI:

```powershell
uv run --locked sme-insight sample_data/fabricated_transactions.csv --business DEMO_MARKET_SHOP --output reports
```

This writes `reports/evidence.html` and `reports/evidence.json`. Reusing the same
output directory replaces those two files. HTML can be printed to PDF from a
browser. [`examples/`](examples/) contains a fabricated example report.

## Tests and sample regeneration

```powershell
uv run --locked python -m unittest discover -s tests -v
uv run --locked python scripts/generate_sample.py
```

The calculation/report tests use Python's standard library. The dashboard
checks additionally use Streamlit's AppTest and skip if Streamlit is absent.
The tests verify exact cash flows, internal-transfer handling, window
boundaries, business separation, missing data, zero denominators, export
escaping, dashboard rendering and note isolation when switching businesses.

Use `uv add <package>` to add a dependency and `uv lock --upgrade-package <package>`
to update one intentionally, then run the tests and commit `pyproject.toml` and
`uv.lock` together. `requirements.txt` is a compatibility list of direct dependency
ranges; `requirements-tested.txt` preserves the original release's direct pins.
`uv.lock` is the complete dependency lock used for development and CI.

## Project map

```text
streamlit_app.py          Dashboard entry point
src/sme_insight/
  analysis.py            Input validation, evidence metrics, observations
  dashboard.py           Upload, views, professional notes, downloads
  reporting.py           HTML / JSON / CSV exports
  cli.py                 Offline report command
sample_data/             Fabricated demonstration and upload template
examples/                Fabricated exported evidence report
tests/                   Calculation, validation, export and UI checks
scripts/                 Sample generation and release packaging
docs/                    Scope, methods, handoff, submission and evaluation
reference/               Both original source instances, tests and notebook code
```

## Repository and submission

Clone the private repository, then follow the installation steps above:

```powershell
git clone https://github.com/attabeezy/sme-credit.git
cd sme-credit
```

The archived reference sources have no imported Git history. Read
[`docs/PROJECT_BRIEF.md`](docs/PROJECT_BRIEF.md) for the agreed product scope,
[`docs/SUBMISSION_BRIEF.md`](docs/SUBMISSION_BRIEF.md) for submission framing,
and [`docs/HANDOFF.md`](docs/HANDOFF.md) for priorities and release details.
For the behavioral features that differ between instances, start with
[`docs/FEATURE_COMPARISON.md`](docs/FEATURE_COMPARISON.md) and the line-linked
[`docs/FEATURE_INVENTORY.csv`](docs/FEATURE_INVENTORY.csv).

## Prototype boundary

Expert-controlled simulations and what-if scenarios are planned, not yet
implemented. Professionals will be able to explore explicit assumptions
alongside recorded evidence. Each scenario must identify its baseline period,
units, assumptions, formulas and limitations, with hypothetical results kept
separate from recorded figures and professional notes. Scenarios will not
produce forecasts, lending recommendations or automated decisions.

This is a local, runnable foundation. It has no authentication, persistent
case store, source-statement verification, or institutional decision workflow.
Uploaded data and notes are held in the running session; the app does not save
them to disk. Downloads are deliberate local exports. This does not guarantee
secure deletion from browser caches, OS memory or swap. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) before adapting it for hosted use.

New starter source is provided under the MIT license in `LICENSE`. Original
reference sources retain their included notices; the starter's license does not
replace those notices. Dependency licenses remain with their respective packages. Provenance and exclusions are
documented in [`docs/PROVENANCE.md`](docs/PROVENANCE.md).
