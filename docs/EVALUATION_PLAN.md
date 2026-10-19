# Evaluation plan

## Completed implementation checks

The release test suite covers hand-computable monetary totals, transfer
exclusion, time-window boundaries, unknown counterparties, sparse balances,
zero denominators, business isolation, input failures, export escaping,
dashboard rendering and notes reset on business changes. The release results
are recorded in `docs/VALIDATION.md`.

These checks establish tested software behavior, not professional usefulness,
statement authenticity or better lending outcomes.

## Proposed professional study — not yet conducted

Recruit intended SME/micro-credit reviewers. Start with fabricated cases and
document role and experience. Use a counterbalanced comparison of the same
review tasks with raw statements/spreadsheets and with the tool. Avoid giving
participants the same case twice in a way that advantages one condition.

Tasks should focus on evidence interpretation rather than approval accuracy:
identify a financing inflow that is not sales, distinguish own-account
transfers, notice a partial period, interpret concentration with unknown
counterparties, and request missing information before asserting capacity.

| Outcome | Measurement |
|---|---|
| Numerical correctness | Compare outputs against independently calculated case reference values |
| Review time | Time to complete a defined evidence-review task |
| Evidence identification | Correctly identified material facts and omissions against a pre-agreed rubric |
| Comprehension | Correct interpretation of inflow versus revenue, net flow versus profit, and coverage limitations |
| Follow-up quality | Blinded rubric-based rating of requests for corroborating information |
| Unsupported inference | Count of unsubstantiated claims about repayment capacity or borrower behavior |
| Usability | Consistent questionnaire plus structured feedback; describe instrument and scoring |

Report sample size, recruitment, task allocation, exclusions, individual-level
variation and study limitations. Predefine rubrics and the analysis approach
before collecting outcomes. Small exploratory studies should be described as
such. Do not claim reduced defaults without a separate outcome study.

## Candidate fabricated challenge cases

- Strong recorded inflows largely explained by owner funding or borrowing.
- Apparent volume inflated by own-account transfers.
- A short export that cannot support two comparable 30-day windows.
- A large unidentified share of inflows masking apparent concentration.
- Sparse or unsynchronized account balances.
- Seasonal changes with partial first/last months.
- Repeated IDs, reversed postings and ambiguous date formats.

The included generator supplies baseline demo histories, not all challenge
cases. Add dedicated fixtures and professional reference answers for this
study rather than claiming the baseline sample is a validated benchmark.
