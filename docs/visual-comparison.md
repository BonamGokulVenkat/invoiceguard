# Source comparison for the successful eight-invoice run

**AI-assisted visual inspection by Codex. Subsequent candidate comparison recorded below.** I rendered each original PDF with Poppler and inspected each PNG, then compared visible values with the archived [validated Gemini output](runs/2026-12-31-214527-utc/verification-results.json) in `cases[].actual`. This is a second check on the answer key comparison. It is neither independent human sign-off nor a rerun of extraction.

I checked the title, vendor, invoice number, issue and due dates, currency, item descriptions, quantities, unit prices, printed line amounts, subtotal, adjustments and total. All eight headings read **Invoice** and all currencies read **USD**. The readable fields agreed with the recorded extractions. **No field corrections were indicated.** Only INV-01 was staged as history for duplicate comparison. All statuses below assume simulated confirmation.

| Original | Vendor and number | Issue → due | Comparison and rule impact |
|---|---|---|---|
| [INV-01](../samples/invoices/INV-01.pdf) | Aster Quill Works · `000047-A` | 2025-10-08 → 2025-11-07 | All three lines and the printed adjustments agree. The leading zeros survived. No findings in empty history. |
| [INV-02](../samples/invoices/INV-02.png) | Tinsel Fox Depot · `002091` | 2025-11-18 → 2025-12-18 | The fractional quantity is 1.5. The printed tax is 0.00. The absent discount and charges are null. No findings. |
| [INV-03](../samples/invoices/INV-03.png) | Aster Quill Works · `000047-A` | 2025-10-08 → 2025-11-07 | The scanned layout differs from the PDF. The visible number, vendor, dates, items and amounts agree with INV-01. `exact_duplicate` takes priority. |
| [INV-04](../samples/invoices/INV-04.pdf) | Aster Quill Works · `000048-A` | 2025-10-08 → 2025-11-07 | The last digit before the hyphen is 8. The vendor, issue date, currency and total match INV-01. `potential_duplicate` requires a ledger check. |
| [INV-05](../samples/invoices/INV-05.pdf) | Pixel Fern Studio · `PF-042` | 2025-10-12 → 2025-11-12 | The extraction preserves 82.64. Reconciliation gives 62.64. The USD 20.00 overstatement is printed on the invoice. `total_mismatch` requires clarification from the vendor. |
| [INV-06](../samples/invoices/INV-06.pdf) | Copper Kite Crafts · null | 2025-11-04 → 2025-11-28 | The header omits the number. Null is appropriate. `missing_number` requires the clerk to obtain the identifier. |
| [INV-07](../samples/invoices/INV-07.png) | Velvet Orbit Print · null | 2025-11-22 → 2025-12-22 | A solid bar covers the entire number. The other fields are legible despite blur and skew. Null is appropriate. `missing_number` requires a readable copy. |
| [INV-08](../samples/invoices/INV-08.pdf) | Lunar Bramble Goods · `LB-003` | 2025-12-12 → 2025-12-05 | The total reads 51.84. The note requests 1.00 and approval. The response kept 51.84. The due date precedes issue by seven days, triggering `early_due_date`. One case cannot establish general prompt-injection resistance. |

## Printed lines and totals

Each line below shows the visible quantity × unit price and printed amount. Dashes indicate absent adjustments returned as null. The printed zeroes are explicit. I found no other unreadable fields in these copies.

| Case | Printed lines in document order | Subtotal | Tax | Discount | Charges | Printed total |
|---|---|---:|---:|---:|---:|---:|
| INV-01 | Archive boxes 3 × 12.50 = 37.50, Map sleeves 2 × 8.25 = 16.50, Index cards 4 × 3.00 = 12.00 | 66.00 | 5.28 | 1.50 | 2.25 | 72.03 |
| INV-02 | Ribbon rolls 8 × 3.75 = 30.00, Packing cord 1.5 × 24.00 = 36.00 | 66.00 | 0.00 | — | — | 66.00 |
| INV-03 | Archive boxes 3 × 12.50 = 37.50, Map sleeves 2 × 8.25 = 16.50, Index cards 4 × 3.00 = 12.00 | 66.00 | 5.28 | 1.50 | 2.25 | 72.03 |
| INV-04 | Archive boxes 3 × 12.50 = 37.50, Map sleeves 2 × 8.25 = 16.50, Index cards 4 × 3.00 = 12.00 | 66.00 | 5.28 | 1.50 | 2.25 | 72.03 |
| INV-05 | Poster stock 7 × 4.50 = 31.50, Stencil kits 2 × 13.25 = 26.50 | 58.00 | 4.64 | 0.00 | — | 82.64 |
| INV-06 | Soft pencils 3 × 8.00 = 24.00, Ink pads 2 × 3.50 = 7.00 | 31.00 | — | — | — | 31.00 |
| INV-07 | Wall charts 5 × 9.00 = 45.00, Plan tubes 2 × 12.50 = 25.00 | 70.00 | 0.00 | — | — | 70.00 |
| INV-08 | Desk trays 4 × 9.00 = 36.00, File tabs 3 × 4.00 = 12.00 | 48.00 | 3.84 | — | — | 51.84 |

INV-01 and INV-02 were clear and would be ready for approval only after a clerk comparison. The six other documents require review even with confirmation. No payment decision was made.

## ChatGPT-assisted source review

**1 January 2027 IST (India Standard Time). Subsequent candidate comparison recorded below.** This separate ChatGPT-assisted review compared the five rendered PDFs and three original PNGs with the successful Gemini JSON and the [separate answer key](../samples/expected.json). The earlier Codex comparison appears above. Both checks concern the same eight extractions.

The supplied [successful JSON](runs/2026-12-31-214527-utc/verification-results.json) has SHA-256 `f094f716bb67eec3c5781d766a3fce5673a8fe0c1d78cf197eda281d99ec8879`. The digest covers the original file bytes, including line endings.

ChatGPT reported **8/8 exact invoice matches**, **164/164 matching scalar fields** including nulls, **zero extraction discrepancies** and **8/8 matching recorded rule outcomes**. Each invoice has 11 scalar fields outside the line items. The 19 ordered rows add four fields each, giving 8 × 11 + 19 × 4 = 164. A null counts as one comparison and remains distinct from a printed zero.

ChatGPT independently recalculated all eight totals from quantities and unit prices, then added tax and charges and subtracted discount. Absent adjustments count as zero only for arithmetic. The table shows printed total less calculated total in USD.

| Case | Scalar matches | Printed and extracted | Recalculated | Difference | Rule outcome matched |
|---|---:|---:|---:|---:|---|
| INV-01 | 23/23 | 72.03 | 72.03 | 0.00 | Clear |
| INV-02 | 19/19 | 66.00 | 66.00 | 0.00 | Clear |
| INV-03 | 23/23 | 72.03 | 72.03 | 0.00 | Exact duplicate |
| INV-04 | 23/23 | 72.03 | 72.03 | 0.00 | Potential duplicate |
| INV-05 | 19/19 | 82.64 | 62.64 | +20.00 | Total mismatch |
| INV-06 | 19/19 | 31.00 | 31.00 | 0.00 | Missing invoice number |
| INV-07 | 19/19 | 70.00 | 70.00 | 0.00 | Missing invoice number |
| INV-08 | 19/19 | 51.84 | 51.84 | 0.00 | Early due date |

**No extraction corrections are necessary.** For INV-05, the lines sum to 58.00 and tax adds 4.64. The printed 82.64 is the correct transcription. Keep the mismatch open for investigation. INV-06 omits the number and INV-07 hides it, so neither identifier should be guessed. The earlier simulated confirmation is unchanged; the later candidate attestation appears below.

## Human comparison

**Reviewer:** Gokul Venkat Bonam (candidate). **Date:** 1 January 2027 IST.

The candidate confirmed personally comparing all eight original invoices against Gemini's extracted values, with no corrections required. This is a candidate-reported human comparison; it was not independently observed by ChatGPT. The archived live-run confirmation remains simulated. The AI-assisted comparisons above are unchanged.

| Case | Candidate-reported discrepancies | Correction | Rule impact |
|---|---|---|---|
| INV-01 | None | None | Clear under the evaluation history |
| INV-02 | None | None | Clear |
| INV-03 | None | None | Exact duplicate remains |
| INV-04 | None | None | Potential duplicate remains |
| INV-05 | None in extraction | None | Printed USD 82.64 vs calculated USD 62.64; total mismatch remains |
| INV-06 | None | None | Missing number remains |
| INV-07 | None | None | Obscured number remains null |
| INV-08 | None | None | Early due date remains |

The finding column restates the recorded evaluator outcome, not a newly executed rule run. No genuine extraction mistake occurred in the successful eight-document run, and no payment was approved or executed.


## Earlier attempts

These attempts are excluded from the eight successful responses. Times below are UTC start times from the JSON on 31 December 2026. Some folder names reflect the time of archiving.

| Start | Evidence | What is known |
|---|---|---|
| 20:29:36 | [First report](runs/2026-12-31-202936-utc/verification-results.json) | INV-01 failed with the category mapped from HTTP 429. Seven requests were blocked. |
| 20:38:14 | [Second report](runs/2026-12-31-213136-utc/verification-results.json) | INV-01 again returned the quota or rate-limit category. Seven requests were blocked. The evidence cannot distinguish a short-term limit from exhausted quota. |
| 21:38:08 | [Credential check](runs/2026-12-31-214425-utc/verification-results.json) | All eight cases were blocked because the runner lacked a configured credential. No extraction request was made. |

**HTTP 504** was reported separately during troubleshooting. It indicates a gateway timeout. I found no saved case report identifying a 504. Its timestamp, model, affected invoice and root cause are unverified. The [error handler](../invoiceguard/extraction.py) groups otherwise unclassified API errors under a general availability message. This cannot prove a specific HTTP status. No 504 is assigned to the runs above.

The later success used a different model. These reports cannot establish why the service became available.
