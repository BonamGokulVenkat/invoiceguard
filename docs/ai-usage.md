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

The [latest evaluation](verification-log.md) produced zero usable extractions after a quota or rate-limit error. The take-home's requested examples of actual extraction mistakes still require successful responses and review against the source documents. Earlier manual smoke tests are separate and excluded from this evaluation.

- **Relevant AI transcripts** — [TODO: insert verified share links or redacted transcript excerpts covering design, extraction, tests and corrections.]
- **Actual hours spent** — [TODO: enter verified total hours and the basis for the estimate.]

Before sharing transcripts, check them for credentials, personal paths and private project content.
