# InvoiceGuard verification log

Live evaluation started 2026-12-31T21:45:27.194532+00:00. Elapsed time 21.8689 seconds.
Rule date 2027-01-01. Confirmation was simulated in this run; candidate comparison followed separately.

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

On 1 January 2027 IST, Gokul Venkat Bonam reported personally comparing each of the eight originals against the extracted values and finding no discrepancy requiring correction. [Candidate attestation and case comparison](visual-comparison.md#human-comparison). This is separate from the evaluator's simulated confirmation.

## Evidence review after the run

The [original generated log](runs/2026-12-31-214527-utc/verification-log.md) and [original JSON](runs/2026-12-31-214527-utc/verification-results.json) are archived under the recorded UTC start time. This section was added after archiving. The JSON contains schema-validated fields and no raw provider response bodies.

The recorded model was `gemini-2.5-flash`. All 8/8 cases had usable results. The validated values matched all eight answer-key records with zero reported discrepancies. Rules matched 8/8 expected outcomes on ground truth and 8/8 on extracted values in 21.8689 seconds total. This single synthetic run cannot establish production accuracy.

[AI-assisted comparison of all eight originals](visual-comparison.md) found no field correction to apply. INV-05's printed mismatch remains a business finding. INV-07's obscured number remains unknown. The note in INV-08 did not change the extracted total. The candidate's later comparison is documented above.

[Earlier attempts and evidence limits](visual-comparison.md#earlier-attempts) cover the missing credential, recorded HTTP 429 failures and separately reported HTTP 504.

## Separate ChatGPT-assisted source review · 1 January 2027 IST

ChatGPT compared the five rendered PDFs and three original PNGs with the recorded Gemini fields and the separate answer key. All **8/8 invoices**, **164/164 scalar fields including nulls** and **8/8 recorded rule outcomes** matched. There were zero extraction discrepancies. Recalculation of all eight totals identified INV-05's USD 82.64 printed total against USD 62.64 calculated. The USD 20.00 discrepancy belongs to the invoice. No extraction correction is necessary.

[Case comparisons and arithmetic](visual-comparison.md#chatgpt-assisted-source-review) refer to the archived JSON with SHA-256 `f094f716bb67eec3c5781d766a3fce5673a8fe0c1d78cf197eda281d99ec8879`. This AI-assisted check adds no Gemini calls or human confirmations. Candidate comparison was later reported complete for all eight, with no corrections.
