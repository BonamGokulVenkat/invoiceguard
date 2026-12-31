# AI interaction transcript excerpts

These are selected, verbatim excerpts from the candidate's ChatGPT mentoring conversation and Codex reports that the candidate pasted into that conversation. They are presented in chronological order; this is not a complete export of either chat. Unrelated conversation, local paths, screenshots and credentials have been omitted. The excerpts describe work in progress, so the test counts and pending items in earlier messages are historical. See [AI usage](ai-usage.md) and [verification log](verification-log.md) for the final evidence.

## 1. Candidate's design constraints (ChatGPT prompt)

> STACK (change only for a good reason)
> Python, Streamlit, Gemini Flash reading PDFs/images directly (no separate OCR), Pydantic, SQLite, pytest, GitHub, Streamlit Community Cloud.
>
> DESIGN RULES
> - AI only extracts. Plain code checks totals, missing fields, dates and duplicates.
> - Duplicates: same vendor + invoice number; also flag same vendor + amount + date.
> - Show the original beside editable fields and re-check after edits.
> - Show "Ready for approval" or "Needs review" with reasons. Never approve payment automatically.
> - Unreadable values stay empty, never guessed.
> - Use only synthetic invoices.

The candidate also specified:

> Never invent test results, hours or features.
> - Keep API keys out of the code and GitHub.
> - Don't send messages or submit anything without my approval.

## 2. Foundation and review (Codex report pasted by candidate)

> **Upload handling** — The app trusted filename extensions. It now checks PDF headers and end markers, decodes images to confirm their format, and shows an error for empty, unreadable or mismatched uploads. I chose a 10 MB upload limit and a 20-megapixel image limit to bound memory use.
>
> **Test coverage** — Added six regression cases for empty, truncated, corrupt and mislabeled files. Each checks that the invoice stays unprocessed and extraction stays disabled.

## 3. Extraction and rule boundary (Codex reports pasted by candidate)

> The automated tests exercised the installed SDK through mocked HTTP responses. **Live Gemini access, extraction accuracy and browser rendering remain unverified.**

> Every upload starts at **Needs review**. **Ready for approval** requires all checks to pass, a successful history lookup and the clerk’s confirmation that they compared the fields with the original. The app never authorizes or executes payment.
> 
> Deterministic checks cover required fields, USD currency, dates, complete line items, negative values, credit notes and arithmetic. Each finding includes a stable code, severity, affected field and message.

## 4. User-interface correction (candidate and Codex)

Candidate:

> i pushed but then i checked the ui

The candidate attached a screenshot showing an unbounded tall receipt. Codex subsequently reported:

> The preview and editor now share a **610-pixel height**. Images default to **Fit page**. **Fit width** lets the clerk scroll through a long receipt while the editor stays in place. The PDF viewer handles its own scrolling. **Download original** retains the uploaded bytes.

## 5. Live verification and troubleshooting (Codex report pasted by candidate)

> Gemini returned **HTTP 429** on INV-01. The evaluator stopped after that request and marked INV-02 through INV-08 as blocked. I verified both saved reports. **No invoice was successfully extracted, so extraction accuracy is still unmeasured.** All eight `rules OK` results came from checks against the ground truth.

Later, the candidate pasted a successful terminal run:

```text
Active model: gemini-2.5-flash
INV-01 rules OK extracted
INV-02 rules OK extracted
INV-03 rules OK extracted
INV-04 rules OK extracted
INV-05 rules OK extracted
INV-06 rules OK extracted
INV-07 rules OK extracted
INV-08 rules OK extracted
```

The recorded report says:

> 8 of 8 usable responses matched exactly. 8 cases in the dataset. Rules on ground truth matched 8 of 8 cases.

## 6. Evidence review (Codex report pasted by candidate)

> **Confirmation was simulated. Human clerk comparison remains pending for all eight invoices.** This was one run on eight synthetic documents, three of which share the same vendor and amounts. It cannot establish production accuracy.

The candidate subsequently reported a personal comparison of all eight originals with no corrections, an estimated six hours of work, and playback confirmation of the edited demo on 1 January 2027 IST. This final statement is a recorded candidate attestation, not a verbatim chat excerpt or an automated result.
