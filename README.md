# InvoiceGuard

**The Invoice That Almost Got Paid** · SmartDocs take-home challenge

Phase 1 lets a city council accounts clerk preview one synthetic PDF, PNG or
JPEG invoice at a time. Uploads are limited to 10 MB and images to 20
megapixels. The app checks PDF headers and end markers. The browser viewer
handles PDF rendering and may report further errors. The app marks uploads
**Uploaded · Unprocessed**. It makes no Gemini calls, checks no invoice
fields and cannot approve payments. Use only synthetic documents.

## Run locally

From the repository root in Git Bash on Windows with Python 3.13 installed, run

```bash
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m streamlit run app.py --server.address localhost
```

Open the local URL printed by Streamlit. Stop the server with Ctrl+C.
On macOS or Linux use python3.13 to create the environment and
`.venv/bin/python` for subsequent commands.

## Optional configuration

No key is needed for previews. The app reads `GEMINI_API_KEY` from the
process environment or a top-level Streamlit secret. Keep local secrets
outside the repository, for example in your home directory's
`.streamlit/secrets.toml`. For Community Cloud use the app's Secrets
settings. Restart Streamlit after changing configuration.

A missing key triggers a notice. Providing a value only hides that notice.
Phase 1 does not verify credentials or enable extraction.

## Verify

```bash
./.venv/Scripts/python.exe -m pip check
./.venv/Scripts/python.exe -m pytest -q
```

For a manual check, upload a synthetic file of each supported type.
Confirm the preview appears, the status remains unprocessed and the
extraction button stays disabled. Remove the file to clear the preview.
