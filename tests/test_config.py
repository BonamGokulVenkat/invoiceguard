import pytest

from invoiceguard.config import gemini_api_key


def test_missing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert gemini_api_key() is None


def test_key_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "  ")
    assert gemini_api_key() is None
    monkeypatch.setenv("GEMINI_API_KEY", "  synthetic-test-value ")
    assert gemini_api_key() == "synthetic-test-value"
