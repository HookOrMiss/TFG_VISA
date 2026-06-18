"""Stub de multímetro digital."""

from __future__ import annotations

from .base_instrument import BaseInstrument


class MultimeterInstrument(BaseInstrument):
    """Driver genérico base para DMM."""

    def measure_voltage_dc(self) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_current_dc(self) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_resistance(self) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")
