# Project instructions

This repository builds analytical evidence for professional SME/micro-credit
review. The professional makes the lending decision outside the application.

- Keep calculations, interpretive questions and human-authored notes distinct.
- Expert-controlled simulations and what-if scenarios are within product scope.
  Keep user-entered assumptions and hypothetical results separate from recorded
  evidence and professional notes. State the baseline period, units, formulas
  and limitations; never present scenarios as predictions or lending advice.
- Never add approval/decline, credit scores, risk bands, default probabilities,
  recommended loan amounts, or prescriptive lending conclusions by default.
- Every observation must identify its period, denominator and calculation.
- Inflows are not automatically revenue; net cash flow is not profit,
  affordability or repayment capacity. Zero recorded activity does not prove
  inactivity or completeness. Category labels are supplied annotations.
- Explicit internal transfers are excluded from external-flow metrics; never
  silently infer transfer matches or currency conversion.
- Keep businesses isolated and account-level balances separate. Do not sum
  unsynchronized last balances or treat transaction balances as daily minima.
- Use fabricated fixtures only. `reference/` preserves both original source
  instances and source-only notebook snapshots at the user's explicit request.
  Do not change those snapshots in place or add raw data/model artifacts.
  Do not expose archived risk scores, target labels, manuscript claims or
  research benchmark numbers as current app outputs.
- Use docs/FEATURE_COMPARISON.md and FEATURE_INVENTORY.csv to migrate useful
  descriptive features from both instances; preserve definitions and missingness.
- Uploaded data stays in session memory unless a separately specified storage
  design is introduced. Do not add cached raw uploads, telemetry or external
  AI/network processing without an explicit product requirement.
- Validate financial calculations with hand-computable fixtures and edge cases.
  Run `uv run python -m unittest discover -s tests -v` after meaningful changes.
- Use uv for Python environments, dependency management and commands. Keep
  `uv.lock` committed; use `uv sync --locked` for a reproducible installation.
- Keep README, input schema, methodology and submission claims aligned.
- Do not describe planned evaluations or hosted capabilities as completed.
