"""Which account environment is the session really talking to?

The "모의투자 사용" checkbox only describes the *next* connection. Once
connected, orders go wherever the authenticated client points, so safety
checks and on-screen badges must ask the live auth object first.
"""

from __future__ import annotations

from typing import Any


def is_mock_session(host: Any, default: bool = False) -> bool:
    """True for a mock-investment session.

    Order of truth: connected auth mode, then the checkbox, then *default*.
    """
    mode = getattr(getattr(host, "auth", None), "mode", None)
    if mode == "mock":
        return True
    if mode == "live":
        return False
    checkbox = getattr(host, "chk_mock", None)
    if checkbox is None:
        return default
    return bool(checkbox.isChecked())
