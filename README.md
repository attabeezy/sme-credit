# SME Credit Insight

**Transaction evidence for SME and micro-credit professionals.**

Upload transaction records, inspect recorded cash flows and data limitations,
and export an evidence brief with your own notes. The professional makes the
lending decision in their institution's process. The app produces no credit
score, risk band, approve/decline output or recommended loan amount.

## What you get

- Strict CSV validation: rows are never silently dropped, filled or recategorized.
- Recorded external inflows, outflows and net flow, with daily, weekly and
  monthly charts and a comparison of the last two 30-day windows.
- Inflow counterparty concentration, repeated outflow counterparties and the
  largest external transactions, each with its denominator stated.
- Coverage checks: days with records, runs of days without records, missing
  balances and unclassified transactions.
- Account-level balance observations and a filterable transaction ledger.
- Evidence-linked review questions and session-only professional notes.
- HTML and JSON evidence exports with a file fingerprint and calculation
  version, plus a monthly-flows CSV.

Figures describe the supplied records only. Inflows are not verified revenue,
net flow is not profit or repayment capacity, and days without records do not
prove inactivity. See [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) for every
definition.

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). Python
3.11 or later is supported. From the project folder:

```bash
uv sync --locked
uv run --locked python -m streamlit run streamlit_app.py
```

Open the localhost URL that Streamlit prints. The app binds to `127.0.0.1` and
opens on a fabricated demonstration with three invented businesses. On
Windows, `./run.ps1` is a launch shortcut after installation.

Installation downloads packages; analysis then runs locally with no API keys
or accounts.

## Use your own data

Choose **Upload transaction CSV** in the sidebar. Start from
[`sample_data/upload_template.csv`](sample_data/upload_template.csv) and follow
[`docs/INPUT_SCHEMA.md`](docs/INPUT_SCHEMA.md). Convert bank or mobile-money
exports to this format before upload; PDF statements and automatic column
mapping are not supported. Each business uses one currency.

## Offline reports

```bash
uv run --locked sme-insight sample_data/fabricated_transactions.csv --business DEMO_MARKET_SHOP --output reports
```

This writes `evidence.html` (printable to PDF from a browser) and
`evidence.json` to the output folder, replacing earlier files of the same name.
[`examples/`](examples/) holds a report generated from the fabricated sample.

## Tests

```bash
uv run --locked python -m unittest discover -s tests -v
```

To regenerate the fabricated sample: `uv run --locked python scripts/generate_sample.py`.

## Data handling and limits

- Uploads and notes stay in the running session and are not saved to disk;
  only deliberate downloads create files.
- The app calls no external services, and Streamlit usage statistics are
  disabled.
- Session data is not securely erased from browser caches, process memory or
  swap.
- There is no authentication, persistent case store, statement verification
  or institutional sign-off. It is a local, single-user tool.

## License

MIT. See [`LICENSE`](LICENSE).
