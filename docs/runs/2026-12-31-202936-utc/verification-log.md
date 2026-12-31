# InvoiceGuard verification log

Live evaluation started 2026-12-31T20:29:36.198709+00:00. Elapsed time 0.6069 seconds.
Rule date 2027-01-01. Confirmation was simulated. Human comparison is pending.

No usable responses. Accuracy is unmeasured. 8 cases in the dataset. Rules on ground truth matched 8 of 8 cases.

Only INV-01 was staged in temporary SQLite after its own check. Ground truth only. No usable baseline response.
The JSON artifact retains the uncorrected validated responses. Manual review must verify any differences against the source files.

| Case | Extraction | Expected | Rules on truth | Rules on extraction | Seconds |
|---|---|---|---|---|---|
| INV-01 | failed / quota_or_rate_limit | clear / Ready for approval | clear / Ready for approval | Untested | 0.5752 |
| INV-02 | blocked / stopped_after_quota_or_rate_limit | clear / Ready for approval | clear / Ready for approval | Untested | — |
| INV-03 | blocked / stopped_after_quota_or_rate_limit | exact_duplicate / Needs review | exact_duplicate / Needs review | Untested | — |
| INV-04 | blocked / stopped_after_quota_or_rate_limit | potential_duplicate / Needs review | potential_duplicate / Needs review | Untested | — |
| INV-05 | blocked / stopped_after_quota_or_rate_limit | total_mismatch / Needs review | total_mismatch / Needs review | Untested | — |
| INV-06 | blocked / stopped_after_quota_or_rate_limit | missing_number / Needs review | missing_number / Needs review | Untested | — |
| INV-07 | blocked / stopped_after_quota_or_rate_limit | missing_number / Needs review | missing_number / Needs review | Untested | — |
| INV-08 | blocked / stopped_after_quota_or_rate_limit | early_due_date / Needs review | early_due_date / Needs review | Untested | — |

## Field discrepancies

No responses were available for comparison.

## Clerk comparison

Pending. Compare each original with the JSON and record the case, observed value, correction, rule impact and reviewer date.
