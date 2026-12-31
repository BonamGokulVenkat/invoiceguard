# InvoiceGuard verification log

Live evaluation started 2026-12-31T21:45:27.194532+00:00. Elapsed time 21.8689 seconds.
Rule date 2027-01-01. Confirmation was simulated. Human comparison is pending.

8 of 8 usable responses matched exactly. 8 cases in the dataset. Rules on ground truth matched 8 of 8 cases.

Only INV-01 was staged in temporary SQLite after its own check. Extraction matched the independent baseline.
The JSON artifact retains the uncorrected validated responses. Manual review must verify any differences against the source files.

| Case | Extraction | Expected | Rules on truth | Rules on extraction | Seconds |
|---|---|---|---|---|---|
| INV-01 | Exact | clear / Ready for approval | clear / Ready for approval | clear / Ready for approval | 2.8123 |
| INV-02 | Exact | clear / Ready for approval | clear / Ready for approval | clear / Ready for approval | 2.6464 |
| INV-03 | Exact | exact_duplicate / Needs review | exact_duplicate / Needs review | exact_duplicate / Needs review | 3.0508 |
| INV-04 | Exact | potential_duplicate / Needs review | potential_duplicate / Needs review | potential_duplicate / Needs review | 2.5519 |
| INV-05 | Exact | total_mismatch / Needs review | total_mismatch / Needs review | total_mismatch / Needs review | 2.7174 |
| INV-06 | Exact | missing_number / Needs review | missing_number / Needs review | missing_number / Needs review | 2.5263 |
| INV-07 | Exact | missing_number / Needs review | missing_number / Needs review | missing_number / Needs review | 2.963 |
| INV-08 | Exact | early_due_date / Needs review | early_due_date / Needs review | early_due_date / Needs review | 2.4619 |

## Field discrepancies

No differences among available responses.

## Clerk comparison

Pending. Compare each original with the JSON and record the case, observed value, correction, rule impact and reviewer date.
