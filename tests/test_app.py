from io import BytesIO

import pytest
from PIL import Image, ImageDraw
from streamlit.testing.v1 import AppTest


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
