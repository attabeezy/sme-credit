# Submission framing — draft, not a completed study

## Working title

**SME Credit: A Transaction Evidence Workspace for Human-Led
Micro-Credit Review**

## Problem and proposed contribution

Professionals reviewing SME and micro-credit applications need to organize
transaction records into understandable evidence. A prediction-focused system
can obscure the distinction between recorded financial activity and a justified
lending decision. This project instead makes calculations, coverage gaps and
follow-up questions visible while leaving interpretation and decisions with
the professional.

The proposed contribution is an inspectable workflow: validated transaction
input, deterministic financial summaries, evidence-linked observations,
explicit uncertainty and a portable review brief separating machine-computed
figures from professional notes.

## Draft abstract

We present a prototype transaction evidence workspace for professional SME and
micro-credit review. The system accepts a canonical transaction CSV and
calculates cash-flow summaries, temporal comparisons, counterparty
concentration and account-level balance observations. It presents each
observation with supporting figures and follow-up questions, alongside
explicit limits on coverage and interpretation. Professionals can add their
own notes and export a traceable evidence brief. The prototype produces no
credit decision or recommended terms. Fabricated cases and automated checks
illustrate the implementation. Evaluation with financial professionals is
planned to assess analytical correctness, review efficiency, comprehension
and the quality of requests for additional evidence.

## What can be demonstrated now

Expert-controlled simulations and what-if scenarios are planned extensions,
not current demonstration capabilities. They will expose professional-entered
assumptions and hypothetical results separately from historical evidence,
with explicit baseline periods, formulas and limitations. They must not be
described as predictive models or evaluated capabilities before implementation
and evaluation.

- A self-contained local upload-and-analysis application.
- Three explicitly fabricated demonstration businesses.
- Reproducible numerical and validation checks.
- Visible caveats about unverified categories and statement completeness.
- A report linking computed evidence, source fingerprint and human notes.

This is an analytics/software prototype. It does not currently implement or
evaluate a new ML model. If the submission requires an AI contribution, the
organizer's criteria must be checked and the scope adjusted honestly. Do not
describe deterministic calculations as a trained AI system.

## Claims to avoid

Do not claim improved lending outcomes, reduced defaults, fairness, regulatory
compliance, deployment readiness, validated professional usefulness or real
customer evaluation. Do not reuse the previous project's AUC values as
evidence for this tool: it has a different objective and no prediction model.
Human review is a workflow boundary, not evidence that the system is accurate
or that every lending risk has been resolved.

## Proposed submission structure

1. Professional review problem and desired evidence workflow.
2. Product scope and distinction between observation and decision.
3. Input contract, calculation methods and handling of uncertainty.
4. Application architecture and fabricated demonstration cases.
5. Verification performed and results actually obtained.
6. Planned or completed professional evaluation, labeled accurately.
7. Limitations, data availability and future institutional integration.

## Information still needed for the final submission

The requested venue/call, track, deadline, length, format, anonymity rules,
eligibility and authorship were not specified. This starter supplies the
technical foundation and draft framing, not a venue-formatted paper or a
submission-ready assertion of novelty. Confirm those details before preparing
the final submission. No venue requirements or dates have been assumed from
the previous research project.
