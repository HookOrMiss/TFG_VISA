"""Clase base para Source Measure Units (SMU)."""

from __future__ import annotations

from .base_instrument import BaseInstrument


class SmuInstrument(BaseInstrument):
    """Driver genérico base para futuras SMU SCPI reales."""

    def set_source_voltage(self, volts: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_source_current(self, amps: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_current_limit(self, amps: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_voltage_limit(self, volts: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_voltage(self) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_current(self) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def output_on(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def output_off(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")
