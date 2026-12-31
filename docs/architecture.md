# InvoiceGuard architecture

A single Streamlit process handles a clerk's draft. Only the extraction button and explicit live evaluator send documents to the Gemini Developer API.

```text
PDF / PNG / JPEG ──► app.py ──► local preview and original download
                         │
                    explicit extraction
                         ▼
              extraction.py → Gemini → models.py → original Invoice
                                                        │
                              workspace.py + review.py ◄┘
                                           │
                                    reviewed Invoice
                                           ▼
                           validation.py + repository.py
                                           │
                              findings and saved matches
                                           ▼
                             clerk comparison and save
                                           │
                                SQLite transaction
```

**Input and extraction.** The default model is `gemini-2.5-flash`. A nonblank `GEMINI_MODEL` environment variable or top-level Streamlit secret overrides it. Changing the model requires fresh verification for any new performance claims.

The app limits uploads to 10 MB. Pillow checks the image format and caps images at 20 megapixels. PDF screening checks the header and end marker. A damaged file can still pass. The 610-pixel preview uses a display copy for image fitting. Download and extraction use the original bytes.

The SDK sends the document inline with an explicit JSON schema. The system instruction treats the document as untrusted and asks for visible values only. The client allows one attempt per click with a 60-second timeout. The app maps quota, connection, permission and malformed-response errors to clerk messages. Pydantic checks types and structure. A plausible but incorrect value can still pass.

**Review.** Session state holds the original extraction and a separate draft. Text inputs preserve invoice identifiers and decimal precision. The editor converts blanks to null and validates JSON against the same strict model, including calendar dates and nested lines. Decimal strings become Python `Decimal` values. Invalid inputs stay visible and block saving. An edit clears the comparison. Reruns check the reviewed values against UTC dates and current history.

**Reconciliation.** The engine compares quantity × unit price with each printed line amount. It compares the sum of printed lines with the subtotal when present and uses that sum plus tax and additional charges less discount for the total. Each comparison allows USD 0.01 inclusive. Incomplete arithmetic produces findings before summary reconciliation. Negative values and recognized credit headings require separate review.

**Duplicate lookup.** SQLite uses case-folded keys with whitespace collapsed. Punctuation and leading zeros survive. The same vendor and number take priority over a potential match on vendor, date, currency and exact numeric total. The arithmetic tolerance applies only to calculations. A missing key disqualifies that matching route. Each match exposes a record ID for comparison. Aliases can hide matches and shared names can create false positives.

**Save.** A clerk can save a review with findings. The repository acquires a SQLite write lock with `BEGIN IMMEDIATE`, reruns the rules and duplicate lookup, then inserts or updates one ID. Updates exclude that ID from matching and check the original extraction. Parameterized SQL stores snapshots, findings, comparison and a UTC timestamp. Amounts use decimal text, dates use ISO format and the file bytes stay outside SQLite.

**Limits.** History shows the most recent explicit save per ID. Another clerk can change the history after that save. The app assumes a single editor per document and has no versioned audit trail. Hosted storage can be shared or lost. Readiness requires an available history check, zero findings and clerk confirmation. The council retains responsibility for independent payment checks and authorization.
