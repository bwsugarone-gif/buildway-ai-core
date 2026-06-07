"""Pytest compatibility helpers."""

import pytest
import sys
import streamlit as _REAL_STREAMLIT


def _ensure_streamlit_secrets_attribute() -> None:
    current = sys.modules.get("streamlit")
    if current is not None and not hasattr(current, "cache_resource"):
        sys.modules["streamlit"] = _REAL_STREAMLIT
    st = sys.modules["streamlit"]

    if not hasattr(st, "secrets"):
        st.secrets = {}


@pytest.fixture(autouse=True)
def ensure_streamlit_secrets_attribute():
    _ensure_streamlit_secrets_attribute()
    yield
    _ensure_streamlit_secrets_attribute()
