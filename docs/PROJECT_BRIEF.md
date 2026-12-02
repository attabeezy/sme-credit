# Product brief

## The change in direction

The motivating comment was:

> we'll have to start a new repo and adapt it for the submission. One mistake
> I made while working on this was. I wanted the model to make the decision.
> In this case instead, it will provide insight to a professional and he will
> make the decision. That will save us a lot of problems

The new project implements that distinction as a product contract:
**the system assembles transaction evidence; a financial professional evaluates
it alongside the rest of the application and makes the decision.**

Keeping a professional in charge narrows the automation scope. The evidence
still needs accurate calculations, transparent limitations, appropriate data
handling and usability testing; a professional's presence does not validate
an inaccurate or misleading insight.

## Users and task

Primary user: a financial analyst, loan officer or SME/micro-credit reviewer.
Transaction records may be supplied by an applicant or prepared by authorized
staff. This local prototype has a single analyst workspace; a separate
applicant portal and access roles are not yet implemented.

The professional needs to understand recorded business cash flows, recurring
outgoings, counterparty dependence, activity changes and missing information.
They also need a portable evidence brief and space to document follow-up.

## Review journey

1. Obtain the relevant transaction records through the organization's process.
2. Prepare a documented canonical CSV and upload it.
3. Correct validation errors; select one business under review.
4. Check coverage, categories, accounts, currency and missing fields.
5. Inspect calculated cash flows, monthly patterns, counterparties and balances.
6. Read evidence-linked observations; seek corroborating evidence as needed.
7. Record the professional's interpretation and questions in their own words.
8. Export the evidence brief and continue the institution's lending process.

## Implemented versus planned

Expert-controlled simulations and what-if scenarios are within scope as
planned functionality. A professional defines the assumptions and examines
their hypothetical effects against an explicit historical baseline. For
example, they could explore changes in recorded inflows or outflows over the
same baseline period. Assumptions are not estimated likelihoods or predictions.

Scenario views and exports must distinguish recorded evidence, user-entered
assumptions, hypothetical calculated results and professional interpretation.
Each scenario must state the selected business, currency, baseline period,
denominators, formulas and limitations. Scenarios must not silently alter
source transactions or imply profit, repayment capacity or recommended terms.

Implemented: CSV validation, descriptive metrics, structured observations,
local upload UI, multi-business selection, professional notes and exports.

Planned: statement-format adapters, user-tested review workflow, authenticated
case management, versioned persistent evidence, reviewer sign-off and integration
with an institution's case system.

Out of current scope: default classification, autonomous decisions,
recommended terms, demographic/psychological inference, and rewriting old
research findings as validation of this tool.

## Acceptance criteria

- A professional can trace each computed observation to fields and formulas.
- A sparse, ambiguous or incomplete file produces a visible limitation or
  validation error, not an invented number.
- Business selection cannot leak another business's notes or figures.
- Exports preserve the source fingerprint, calculation version, limitations
  and distinction between computed evidence and professional interpretation.
- No user flow implies that the tool approved, declined or set credit terms.

## Naming and presentation

Working name: **SME Credit**. It can be renamed for the submission.
Describe it as an analytical workspace or transaction evidence assistant.
Avoid presenting generic transaction patterns as judgments about a person.
