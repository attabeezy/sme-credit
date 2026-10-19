# Transaction CSV contract

UTF-8 comma-separated CSV with a header row. Names are case-sensitive and use
the spellings below. One row is one posted transaction; pending, reversed and
duplicated provider records must be resolved in a documented adapter before
upload. The application does not infer reversals or reconcile raw statements.

| Column | Required | Contract |
|---|---|---|
| business_id | yes | Stable, preferably pseudonymous business identifier |
| account_id | yes | Account identifier within business; not a full account number |
| transaction_id | yes | Unique within business + account |
| timestamp | yes | ISO date/time, e.g. `2026-01-31T14:30:00`; date-only also accepted |
| direction | yes | `in` or `out` from the reviewed account's perspective |
| amount | yes | Non-negative decimal, at most two decimal places; no separators or symbols |
| currency | yes | Three ASCII letters, e.g. `GHS`; no automatic conversion |
| category | no | One of the documented labels below; blank becomes `other` |
| counterparty_id | no | Stable pseudonym; blank means unknown |
| balance_after | no | Signed decimal balance after posting; blank means unavailable |

Dates use the statement's local clock, without timezone suffixes. Normalize
all accounts to one documented local timezone before combining them. Date-only
records have unknown intraday order. Duplicate latest timestamps cause the
latest account balance to be withheld rather than guessed.

## Categories

| Label | Direction | Interpretation |
|---|---|---|
| customer_receipt | in | Supplied classification as a customer receipt; unverified |
| supplier_payment | out | Supplied supplier payment |
| operating_expense | out | Supplied business operating expense |
| financing_inflow | in | Loan or other financing received |
| debt_payment | out | Supplied debt payment; principal/interest not distinguished |
| owner_transfer | either | Owner contribution or withdrawal |
| internal_transfer | either | Transfer between accounts of the same reviewed business |
| other | either | Unclassified or unsupported interpretation |

Classification must come from a documented source or human review. Raw mobile
money types such as `CREDIT`, `TRANSFER` or `CASH_OUT` do not establish whether
a flow is sales, borrowing or an internal transfer. Do not automatically map
`CREDIT` to customer sales or `DEBIT` to business expense.

## Validation and limits

- Required values cannot be blank. Duplicate column names, duplicate IDs within
  an account, malformed row lengths and unsupported categories are rejected.
- A business may have several accounts, but only one currency per uploaded
  business. Separate multi-currency histories for explicit review; do not
  combine totals across currencies. Currency codes are syntax-checked, not
  looked up in an exchange-rate or currency registry.
- Maximum upload: 20 MiB; maximum 100,000 transactions. Each field is limited
  to 256 characters. A business may span at most 3,660 days between its first
  and last supplied transaction.
- Amounts and balances must be finite and no greater than 1 trillion in
  magnitude. Two-decimal arithmetic is intentional; currencies with different
  minor-unit conventions need an explicit extension.
- Unknown extra columns are ignored analytically. They are still present in
  the uploaded bytes in memory: remove unnecessary identifiers before upload.
- No rows are silently dropped, deduplicated, winsorized, filled or recategorized.
- Zero-value transactions are allowed and count toward activity; they contribute
  no monetary amount. They are excluded from positive-inflow concentration.

## Coverage and transfers

The observed period is first-to-last supplied transaction, not a confirmed
statement boundary. Missing days can mean no activity, a partial export or
activity outside the supplied accounts. Completeness must be checked separately.
Both sides of a known own-account transfer should be tagged `internal_transfer`
where present. All tagged internal flows are excluded from external totals,
even if only one leg appears; matching or verifying transfer pairs is not
implemented. Untagged transfers can inflate the apparent external flows.
