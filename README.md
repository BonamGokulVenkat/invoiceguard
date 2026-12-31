# The Invoice That Almost Got Paid: Gokul Venkat Bonam

## The problem, in my words

A clerk can check every amount on a scan and still miss the most important fact about it. The council may already have a copy on file. In my samples, INV-01 is a digital PDF and INV-03 is a scan of the same invoice. Both add up. The second one needs a history check.

I built InvoiceGuard to let a clerk compare the original with extracted values, correct mistakes and see why an invoice needs attention. **Ready for approval** requires a clear review and an explicit human comparison. The council handles authorization and payment separately.

## Questions I asked (and the answers), and questions I'd still ask

I asked SmartDocs how to identify duplicates and reissues, which fields and rounding tolerance to enforce, what history is available and whether external AI processing is permitted under the retention policy. **All four answers are unverified.**

I'd still ask who can resolve a disputed duplicate and which supplier identifier the council uses across systems. [Questions sent, working decisions and follow-ups](docs/questions-and-assumptions.md)

## Assumptions I made

- Use synthetic documents only. One clerk works on one invoice per session. I limited the arithmetic rules to USD.
- Require vendor, invoice number, issue date, currency, complete line items and printed total. Compare each calculation to within USD 0.01 inclusive. Missing tax, discount and additional charges count as zero only for reconciliation. Inspect every blank.
- Search all explicitly saved reviews, including those with unresolved findings. Matching vendor and invoice number flags an exact duplicate. Matching vendor, date, currency and exact numeric total flags a potential duplicate. Both require investigation. Vendor aliases can evade detection, and a legitimate reissue can match a saved record.

## What I built and how to run it

Streamlit displays one PDF, PNG or JPEG beside the editable fields. Gemini proposes a structured extraction. Pydantic validates the response. Python checks the reviewed values with Decimal arithmetic and SQLite history. An explicit save repeats the duplicate check inside the write transaction. [Architecture and rule details](docs/architecture.md)

**Windows Git Bash** — From the repository root with Python 3.13 installed, run

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m streamlit run app.py --server.address localhost
```

Open the local URL Streamlit prints. Preview works without credentials. For extraction, stop Streamlit with Ctrl+C and run the following in the same Git Bash session. The prompt hides the key. Keep it out of the repository, screenshots and transcripts.

```bash
read -rsp 'Gemini API key: ' GEMINI_API_KEY && echo
export GEMINI_API_KEY
./.venv/Scripts/python.exe -m streamlit run app.py --server.address localhost
```

The configured default is `gemini-2.5-flash`. Set `GEMINI_MODEL` before starting the app to select an accessible model supporting PDFs, images and structured JSON. Check project access and quota. Each explicit extraction sends the original file to Google and can incur charges. The CLI reads environment variables directly. Streamlit also exposes top-level secrets to the app. Clear the session credential with `unset GEMINI_API_KEY` when finished.

**Try the workflow.** Upload [INV-01](samples/invoices/INV-01.pdf), choose **Extract with AI** and check the vendor, number, dates, totals and lines against the preview. For tall scans, switch from **Fit page** to **Fit width**. Preserve leading zeros and use plain decimal text. Inspect **Technical details** for original and reviewed values. Every edit clears confirmation. Invalid dates or amounts stay visible and block saving.

Confirm only after checking the document. Use **Save review** to retain a checked invoice, including one needing investigation. **Update review** keeps the ID and original extraction. **Review History** shows the last saved status. Reloading can lose unsaved corrections. To try an exact match, save INV-01 first, then review [INV-03](samples/invoices/INV-03.png).

**Deployment instructions for Streamlit Community Cloud.** Once the intended files are in an accessible GitHub repository, select the repository and branch in Community Cloud, set the entry point to `app.py` and select Python 3.13. In Advanced settings, enter `GEMINI_API_KEY` and optional `GEMINI_MODEL` as top-level secrets. Launch the app and check preview and extraction with synthetic files. The [hosted prototype](https://invoiceguard-1.streamlit.app/) was opened in Brave on 1 January 2027 IST; the review workspace and saved history were visible. The candidate's recorded demo shows extraction and review. A fresh anonymous end-to-end extraction was not independently repeated during final submission preparation.

Hosted SQLite can be shared across users and disappear on restart or redeployment. The app has no user isolation or complete payment history. Check the authoritative ledger before acting.

## How I checked it works

I reran the full suite on Windows with Python 3.13.7. **121 tests passed**. The tests use mocked Gemini responses, Streamlit AppTest and temporary SQLite databases. The separate offline evaluator matched **8/8 expected findings and simulated review outcomes** using the [answer key](samples/expected.json). It checks INV-01 against empty history, then stages only the known-correct INV-01 for the remaining comparisons.

```bash
./.venv/Scripts/python.exe -m pip check
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe -m scripts.evaluate_invoices
```

[Eight synthetic originals](samples/invoices) include two clean controls, two duplicate cases, an incorrect printed total, an omitted number, an obscured number and an early due date with a misleading instruction. INV-05 should extract as printed at USD 82.64. The rules should flag the USD 20.00 difference from the reconciled USD 62.64. This is a deliberate document error.

To regenerate the samples, install the generation-only dependency and run

```bash
./.venv/Scripts/python.exe -m pip install reportlab==4.4.4
./.venv/Scripts/python.exe -m scripts.generate_samples
```

**Recorded live result** — On 31 December 2026 at 21:45:27 UTC, `gemini-2.5-flash` returned **8/8 usable extractions in 21.8689 seconds**. All eight validated invoices matched the separately authored answer key exactly, including line order, decimal text and nulls. The runner reported **zero field discrepancies**. Findings and simulated review outcomes matched in **8/8 cases on ground truth** and **8/8 on the extracted values**.

The run covered eight synthetic documents, including repeated invoice data. Confirmation was simulated. The [Codex visual inspection](docs/visual-comparison.md) and a [separate ChatGPT-assisted source review](docs/visual-comparison.md#chatgpt-assisted-source-review) examined the same recorded outputs. On 1 January 2027 IST, ChatGPT compared the originals, JSON and answer key. All 164 scalar fields including nulls matched. It recalculated all eight totals and confirmed the printed discrepancy on INV-05. No extraction correction was needed. **Candidate comparison completed:** on 1 January 2027 IST, Gokul Venkat Bonam reported personally comparing all eight originals with Gemini’s extracted values and finding no corrections. This is a separate candidate attestation, not an automated test result. This small run cannot establish production accuracy.

[Original run JSON](docs/runs/2026-12-31-214527-utc/verification-results.json) · [Original run log](docs/runs/2026-12-31-214527-utc/verification-log.md) · [Verification history and limitations](docs/verification-log.md)

Earlier manual live smoke tests were separate from this eight-document run. I excluded them from the results because I could not verify field-by-field comparisons for them.

The [run history](docs/visual-comparison.md#earlier-attempts) distinguishes missing credentials, HTTP 429 and the separately reported HTTP 504. I have no verified root cause for the service errors.

The offline command above checks rules locally. The optional command below sends files to Gemini and replaces the two working reports in `docs/`. Archive those reports before another run. The timestamped evidence above is separate.

```bash
./.venv/Scripts/python.exe -m scripts.evaluate_invoices --live
```

## How I used AI tools

I used Codex for implementation, test design, troubleshooting and documentation. At runtime, Gemini reads visible fields. The application runs the rules and the clerk checks the original. [AI usage and evidence](docs/ai-usage.md)

**Relevant AI transcripts** — [Redacted transcript excerpts](docs/ai-transcript-excerpts.md) from the mentoring conversation and candidate-shared Codex reports.

**Actual hours spent** — approximately **6 hours**, candidate estimate for implementation, testing, troubleshooting and demo.

## What I'd do next with more time

1. Have an independent council clerk repeat the candidate's comparison. Test unfamiliar layouts, handwriting and multi-page invoices; record genuine extraction mistakes and changes in findings.
2. Confirm the council's rounding and reissue policies. Test them against supplier IDs and the actual ledger interface.
3. Agree on retention and external processing before introducing real data. Add authenticated access, durable storage and a versioned review trail.

## Demo: [3-minute walkthrough](https://drive.google.com/file/d/1JaBmqgwaF6vMox6va08wQVZ10ACUUJNN/view?usp=drivesdk)

The candidate confirmed playback and narration alignment. The recording demonstrates extraction, review, total mismatch, duplicate detection and saved history. [Hosted prototype](https://invoiceguard-1.streamlit.app/).
