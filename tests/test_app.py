from io import BytesIO
from unittest.mock import Mock

import pytest
from PIL import Image, ImageDraw
from streamlit.testing.v1 import AppTest

from invoiceguard.extraction import ExtractionError
from invoiceguard.models import Invoice


@pytest.mark.parametrize(
    ("extension", "mime", "element"),
    [
        ("png", "image/png", "image"),
        ("jpeg", "image/jpeg", "image"),
        ("jpg", "image/jpeg", "image"),
        ("pdf", "application/pdf", "bidi_component"),
    ],
)
def test_preview_without_key(
    monkeypatch: pytest.MonkeyPatch, extension: str, mime: str, element: str
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    image = Image.new("RGB", (320, 120), "white")
    ImageDraw.Draw(image).text((10, 10), "Synthetic invoice", fill="black")
    buffer = BytesIO()
    image.save(buffer, format=mime.split("/")[-1].upper())

    app = AppTest.from_file("../app.py", default_timeout=15).run()
    assert "key missing" in app.info[0].value
    uploader = app.file_uploader[0]
    uploader.upload(f"sample.{extension}", buffer.getvalue(), mime).run()
    assert not app.exception
    assert app.get(element)
    assert app.warning[0].value == "Uploaded · Unprocessed"
    assert app.button[0].disabled
    assert "ready for approval" not in str(app).lower()
    app.file_uploader[0].clear().run()
    assert not app.exception and not app.warning and not app.get(element)


@pytest.mark.parametrize(
    ("filename", "data", "message"),
    [
        ("empty.pdf", b"", "empty"),
        ("fake.pdf", b"synthetic", "complete PDF"),
        ("partial.pdf", b"%PDF-1.7", "complete PDF"),
        ("fake.jpg", b"synthetic", "readable PNG or JPEG"),
        ("fake.png", b"%PDF-1.7\n%%EOF", "readable PNG or JPEG"),
    ],
)
def test_unreadable_upload(
    monkeypatch: pytest.MonkeyPatch, filename: str, data: bytes, message: str
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    app.file_uploader[0].upload(filename, data).run()
    assert not app.exception
    assert message in app.error[0].value
    assert app.warning[0].value == "Uploaded · Unprocessed"
    assert not app.get("image") and not app.get("bidi_component")
    assert app.button[0].disabled


def test_mislabeled_image(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "white").save(buffer, format="PNG")
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    uploader = app.file_uploader[0]
    uploader.upload("sample.jpg", buffer.getvalue(), "image/jpeg").run()
    assert not app.exception and not app.get("image")
    assert "matching extension" in app.error[0].value


def test_configured_key_stays_private(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    dummy = "synthetic-test-value"
    monkeypatch.setenv("GEMINI_API_KEY", dummy)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    assert not app.exception and not app.info
    assert app.button[0].disabled
    assert dummy not in str(app) + caplog.text


def test_click_and_replace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-value")
    result = Invoice.model_validate(
        {**dict.fromkeys(Invoice.model_fields), "invoice_number": "0001"}
    )
    extract = Mock(return_value=result)
    monkeypatch.setattr("invoiceguard.extraction.extract_invoice", extract)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "white").save(buffer, format="PNG")
    data = buffer.getvalue()
    app.file_uploader[0].upload("sample.png", data, "image/png").run()
    assert not app.button[0].disabled
    extract.assert_not_called()
    app.button[0].click().run()
    app.run()
    extract.assert_called_once_with(data, "image/png")
    assert not app.exception and app.get("image")
    assert app.warning[0].value == "Needs review"
    assert "0001" in app.json[0].value

    uploader = app.file_uploader[0]
    uploader.upload("sample.png", data + b"test", "image/png").run()
    assert not app.json and app.warning[0].value == "Uploaded · Unprocessed"
    extract.assert_called_once()
    extract.side_effect = ExtractionError("Try again later.")
    app.button[0].click().run()
    assert not app.exception and app.error[0].value == "Try again later."
    assert not app.json and app.get("image")
    assert extract.call_count == 2

    extract.side_effect = None
    app.button[0].click().run()
    assert app.json
    app.file_uploader[0].clear().run()
    assert not app.json and not app.warning
    assert app.button[0].disabled and extract.call_count == 3


def test_invalid_upload_disables_extraction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-value")
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    uploader = app.file_uploader[0]
    uploader.upload("broken.pdf", b"invalid", "application/pdf").run()
    assert app.error and app.button[0].disabled
