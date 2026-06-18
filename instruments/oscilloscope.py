"""Stub de osciloscopio."""

from __future__ import annotations

from .base_instrument import BaseInstrument


class OscilloscopeInstrument(BaseInstrument):
    """Driver genérico base para osciloscopios."""

    def autoscale(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def run(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def stop(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def single(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_frequency(self, channel: int = 1) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_vpp(self, channel: int = 1) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_vrms(self, channel: int = 1) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_mean(self, channel: int = 1) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def measure_offset(self, channel: int = 1) -> float:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def acquire_voltage_samples(self, channel: int = 1, num_samples: int = 100) -> list[float]:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def get_error(self) -> str:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")
