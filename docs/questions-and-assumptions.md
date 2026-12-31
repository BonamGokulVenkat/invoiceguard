# Questions and assumptions

I sent four questions to SmartDocs. The wording below summarizes the topics. I have no verified replies. The working decisions are mine and need confirmation before use with council records.

| Question sent | Reply | Working decision |
|---|---|---|
| What identifies a duplicate, and how should a corrected or reissued invoice be handled? | Unanswered | Flag the same vendor and invoice number even if the total changes. Ask the clerk to check the prior record and the reason for reissue. |
| Which fields must be present, and what rounding difference is acceptable? | Unanswered | Require the vendor, number, issue date, USD currency, complete lines and total. Allow an absolute difference of up to USD 0.01 per calculation. |
| What invoice or payment history will be available for comparison? | Unanswered | Search saved reviews in local SQLite. Check the council's authoritative ledger separately. |
| May an external AI service receive invoices, and what retention limits apply to documents, prompts and results? | Unanswered | Use synthetic documents only. Treat permission, provider retention and council retention requirements as unresolved. |

## Decisions that affect a review

- A potential duplicate shares the normalized vendor, invoice date, currency and exact numeric total. Changing the number can therefore leave a potential match. If a vendor reuses an identifier for a legitimate reissue, an exact match still blocks readiness. The app has no override for a reissue.
- A due date and subtotal are optional. Missing tax, additional charges and discount count as zero solely for reconciliation. A blank might be an extraction omission. The clerk must inspect it before confirming.
- USD is the only supported currency. Dates use the current UTC day in the workspace. The sample evaluator uses the fixed date in the answer key.
- The clerk may explicitly save a validly typed record with missing information or review findings. Each edit clears comparison. Payment authorization stays with the council's separate process.

## Questions I would still ask

- Which supplier ID and accounts-payable system should a clerk use to resolve vendor aliases, cancellations, credits and reissues?
- Should the council round each printed line or only the final sum? Which tax, discount and credit conventions are in scope?
- Who can correct, confirm and authorize a record? What evidence must survive each edit, and for how long?
- Which approved processing location, access controls and retention settings must be in place before any real document leaves the council?
