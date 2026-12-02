# New project handoff

## Scope carried forward

Users supply transactions. The application produces descriptive financial
evidence. A professional reviews that evidence, obtains context and makes the
lending decision in the institution's workflow. The existing prediction
research is background, not a validation claim for the new application.

## Included in the archive

Runnable Streamlit application; standalone analytical engine and CLI; upload
contract; fabricated data and generator; example HTML/JSON reports; calculation
and UI tests; local configuration; packaging utility; MIT license; architecture,
methods, product brief, evaluation plan and draft submission framing.
Both original instances are preserved under `reference/`, including their
Python source, synthetic parameters, tests, dependency metadata, supporting
docs and code-only notebook snapshots. The real-data instance also includes
the existing presentation-app source, tests and configuration. Feature
differences and definition mismatches are mapped in `docs/FEATURE_COMPARISON.md`
and `docs/FEATURE_INVENTORY.csv`.

The top-level `MANIFEST.sha256` lists checksums for all packaged project files
except itself. The ZIP has a sibling `.sha256` checksum file. Neither file is
a digital signature or source authentication.

## Suggested next work

Expert-controlled simulations and what-if scenarios are now within the planned
scope. Agree useful assumptions and baseline comparisons with professionals
before implementation. Keep assumptions and hypothetical calculations distinct
from recorded evidence and notes; expose formulas and limitations without
producing predictions or lending recommendations. No scenario tool is
implemented in the current release.

1. Run the app and inspect the fabricated demonstration with a financial
   professional. Confirm the evidence they need and language they understand.
2. Confirm the intended submission's requirements and whether an analytics
   prototype fits the chosen track.
3. Agree a real transaction export format and build one tested adapter. Keep
   direction, reversals, timezones and categories explicit.
4. Add fabricated challenge cases and independent reference calculations.
5. Conduct the proposed professional evaluation and report only observed results.
6. Specify applicant/staff roles, storage, retention and sign-off if moving
   from this local starter to a hosted service.

## Environment and packaging

Use uv by default. `pyproject.toml` declares dependencies and `uv.lock` locks
the complete dependency graph. `.python-version` selects Python 3.13 for local
development; CI also tests Python 3.11. Run `uv sync --locked` to create the
isolated environment. `requirements.txt` remains a direct-dependency compatibility
list; `requirements-tested.txt` records the original release's direct pins.

To regenerate the fabricated examples, install the package and run:

```powershell
uv run --locked python scripts/generate_sample.py
uv run --locked python -m sme_insight.cli sample_data/fabricated_transactions.csv --business DEMO_MARKET_SHOP --output examples
```

To rebuild the release after changes:

```powershell
uv run --locked python -m unittest discover -s tests -v
uv run --locked python scripts/package_release.py
```

The packager includes only an explicit project-file allowlist and rejects
symlinks. It excludes virtual environments, caches, uploads, working reports,
Git metadata and arbitrary unlisted files. `examples/` is for the supplied
fabricated output only. Never replace its fixtures with real customer data.
Reference entries are checked against their snapshot hashes when packaging.

The private remote is `https://github.com/attabeezy/sme-credit`. No existing
source project was modified as part of producing this starter.
