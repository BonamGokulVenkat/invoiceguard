# AI usage

## Development

I used OpenAI Codex to inspect the repository, plan the clerk workflow, write and review Python, generate synthetic samples, design tests and draft documentation. I specified the comparison requirement, the USD 0.01 tolerance, the two duplicate rules and the boundary around payment decisions.

Two examples of how I checked AI-assisted work are visible in the repository.

- The [extraction tests](../tests/test_extraction.py) exercise the installed SDK through a mocked HTTP transport. They check the actual request structure, byte encoding and failure handling. A mock can establish that the application sent the intended schema. It cannot establish how accurately the service reads an invoice.
- The [sample generator](../scripts/generate_samples.py) and [expected values](../samples/expected.json) use separate inputs. Codex assisted with both. The answer key is independent of Gemini responses and production calculations. A clerk's independent comparison is still pending.

## Runtime

The app asks Gemini to copy visible fields from one synthetic document. Google receives the original document bytes on extraction. The instruction requests null for uncertainty and tells the model to ignore document instructions. The model can still misread a digit, omit a row or follow an embedded request. INV-08 tests that risk. Its printed total is USD 51.84.

Python checks required fields, dates, arithmetic and saved records. The clerk must compare each field and decide whether to escalate. The comparison checkbox records the clerk's statement. It cannot establish how thoroughly the comparison took place.

## Evidence and disclosure

The [archived live run](runs/2026-12-31-214527-utc/verification-results.json) used `gemini-2.5-flash` for eight synthetic invoices. All eight usable outputs matched the expected data. The rules matched all eight expected results on both inputs. Total elapsed time was 21.8689 seconds. Confirmation was simulated and the human comparison remains pending.

Codex rendered five PDFs and inspected three PNGs against the recorded actual values. The [AI-assisted case notes](visual-comparison.md) identify the incorrect printed total, obscured identifier and misleading instruction. There were zero reported field discrepancies in this small run. These results provide no production accuracy estimate. Earlier smoke tests are excluded.

**Separate ChatGPT-assisted review, 1 January 2027 IST.** ChatGPT visually inspected five rendered PDFs and three PNG originals against Gemini’s archived values and the separate answer key. It checked 164 scalar fields including nulls and recalculated eight totals. All eight invoices matched exactly, all 164 fields agreed and all eight recorded rule outcomes matched. No extraction corrections were necessary. INV-05 faithfully reproduced the USD 82.64 printed total even though the arithmetic gives USD 62.64.

The [source review](visual-comparison.md#chatgpt-assisted-source-review) and the earlier Codex inspection both used the same successful run. Confirmation was simulated. Human verification by the candidate is pending.

- **Relevant AI transcripts** — [TODO: insert verified share links or redacted transcript excerpts covering design, extraction, tests and corrections.]
- **Actual hours spent** — [TODO: enter verified total hours and the basis for the estimate.]

Before sharing transcripts, check them for credentials, personal paths and private project content.
