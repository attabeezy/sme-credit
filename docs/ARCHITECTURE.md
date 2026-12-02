# Architecture and extension points

## Current system

```text
Canonical CSV bytes
  → parse_csv: schema, values, uniqueness, category and currency checks
  → select one business
  → analyze: deterministic cash-flow and pattern evidence
  → dashboard: evidence views + questions + session-only human notes
  → reporting: printable HTML / JSON bundle / monthly CSV
```

`analysis.py` and `reporting.py` depend only on Python's standard library.
Streamlit and pandas are presentation dependencies. The CLI and dashboard use
the same analytical function, so calculations are not duplicated in UI code.
The root Streamlit entry point also works from an extracted folder without
an editable package install. `uv sync --locked` installs the package and CLI
in the isolated project environment.

The `Transaction` dataclass is immutable. The analyzer isolates the selected
business and reports missing information explicitly. Money is summed as
decimal values. HTML escapes source fields and notes; CSV string exports
neutralize common spreadsheet-formula prefixes. JSON retains data values as
data. Neither export executes uploaded content.

## State and storage

There is no database, authentication service, upload directory or raw-file
cache. The dashboard reads bytes from Streamlit's uploader, analyzes them
inside the running process and holds notes in session state. Notes reset when
the business or input hash changes. Deliberate downloads create files on the
user's machine. The CLI explicitly writes to its chosen output directory.

The sample and template are read-only local assets. The app uses no external
API, credentials, model service or telemetry added by this project. Streamlit
usage statistics are disabled in the supplied configuration. This is a local
prototype, not a completed multi-user service or a secure deletion guarantee.

## Next implementation work

1. **Statement adapters:** one parser per provider; explicit timezone,
   direction, reversal and category rules; source-to-normalized-row provenance.
   Do not add a permissive parser that guesses ambiguous columns or dates.
2. **Case store:** business/application IDs, immutable source references,
   normalized transaction versions, analysis versions and professional notes.
   Define retention and deletion before saving real uploads.
3. **Hosted user workflow:** authenticated applicant/staff upload, case-level
   access controls, isolated storage, organization boundaries and access logs.
4. **Professional sign-off:** authenticated identity and time-stamped review
   revisions. A self-entered name in this starter is not sign-off.
5. **Evidence validation:** statement coverage and account reconciliation,
   transfer confirmation and documented category correction by a professional.
6. **Institutional integration:** attach evidence to an existing case process.
   Lending decisions remain outside the analytical engine.

The source fingerprint is useful provenance, but the report is not an immutable
audit record. If a hosted service is built, test access boundaries and lifecycle
behavior in addition to the calculation suite.

## Analyst workspace presentation

Six sidebar views separate overview, cash flows, counterparties/categories,
accounts/transactions, data quality and professional review/export. The
`presentation.py` helpers create calendar chart buckets and ledger projections
from validated records scoped to one business. Chart totals use decimal
arithmetic before serialization; they exclude explicitly tagged internal
transfers. Ledger filters affect the displayed records only, not the analytical
result or exports. Account charts use unconnected balance observations.

Professional notes have session-state values independent of the page widgets,
so navigation preserves them. A changed input fingerprint or business resets
notes and view filters; clearing or invalidating the upload also clears that
review context. Nothing is added to persistent storage.

## Planned expert-controlled scenarios

Scenario calculations can be deterministic and do not require a model. Keep
the source transactions and baseline analysis intact; apply explicit expert
assumptions to a separate hypothetical calculation. Scope each scenario to
one business, currency and stated baseline period. Preserve missingness and
the existing transfer and account-balance rules. Show the assumptions,
formulas, units, denominators and limitations alongside baseline and scenario
results. Any future scenario export must preserve this separation from
recorded evidence and human notes. Scenario controls are not implemented yet.

## Optional future model use

A model is not required for the current product. A separately evaluated model
could help categorize transactions or summarize evidence, provided it exposes
uncertainty, citations to records and professional correction. It should not
silently convert uncertain classification into verified revenue. Introducing
external AI processing changes the data flow and needs a specified handling
design. Historical default models are not imported as descriptive insight.
