"""Utilidades comunes del proyecto."""

from __future__ import annotations

from pathlib import Path


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def classify_instrument_type(idn: str) -> str:
    normalized = (idn or "").lower()

    if "keithley" in normalized and "2450" in normalized:
        return "smu"
    if "keithley" in normalized and "2280s" in normalized:
        return "power_supply"
    if any(token in normalized for token in ("power", "psu", "e36", "dp8")):
        return "power_supply"
    if any(token in normalized for token in ("dmm", "multimeter", "344", "2000", "6500")):
        return "multimeter"
    if any(vendor in normalized for vendor in ("keysight", "agilent")) and "335" in normalized:
        return "function_generator"
    if any(token in normalized for token in ("generator", "func", "fg-", "awg")):
        return "function_generator"
    if any(token in normalized for token in ("smu", "sourcemeter", "source meter")):
        return "smu"
    if any(vendor in normalized for vendor in ("keysight", "agilent")) and any(
        hint in normalized for hint in ("2000 x", "2000x", "dsox2", "msox2")
    ):
        return "oscilloscope"
    if any(token in normalized for token in ("oscillo", "scope", "dso", "mso")):
        return "oscilloscope"
    return "unknown"
