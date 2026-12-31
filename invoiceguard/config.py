"""Read configuration without persisting credentials."""

import os


def gemini_api_key() -> str | None:
    """Streamlit also exposes top-level secrets in the environment."""
    return os.getenv("GEMINI_API_KEY", "").strip() or None
