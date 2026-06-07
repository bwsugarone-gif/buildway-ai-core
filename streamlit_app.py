"""Buildway AI Core default Streamlit entrypoint.

Currently launches Stock AI. Future apps should live under apps/<app_name>/.
"""
from apps.stock_ai import app  # noqa: F401
