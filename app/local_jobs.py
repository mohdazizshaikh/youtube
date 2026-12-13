"""Reconstructed shared clock contract, not the missing historical job engine.
Recovered Increment 093 callers require now() returning a UTC timestamp.
"""
from datetime import datetime, timezone


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
