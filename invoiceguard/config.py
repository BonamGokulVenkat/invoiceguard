"""Read configuration without persisting credentials."""

import os

DEFAULT_MODEL = "gemini-3.6-flash"


def gemini_api_key() -> str | None:
    """Streamlit also exposes top-level secrets in the environment."""
    return os.getenv("GEMINI_API_KEY", "").strip() or None


def gemini_model() -> str:
    """Select the Gemini model independently of the credential."""
    return os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
