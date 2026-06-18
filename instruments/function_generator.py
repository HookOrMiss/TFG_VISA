"""Stub de generador de funciones."""

from __future__ import annotations

from .base_instrument import BaseInstrument


class FunctionGeneratorInstrument(BaseInstrument):
    """Driver genérico base para generadores."""

    def set_waveform(self, waveform: str) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_frequency(self, hz: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_amplitude(self, volts: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_offset(self, volts: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_channel(self, channel: int) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_output_load(self, load: str | float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_phase(self, degrees: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_square_duty_cycle(self, percent: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_ramp_symmetry(self, percent: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_pulse_width(self, seconds: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_pulse_lead_edge(self, seconds: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def set_pulse_trail_edge(self, seconds: float) -> None:  # noqa: ARG002
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def output_on(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")

    def output_off(self) -> None:
        raise NotImplementedError("Stub: implementar según modelo/fabricante")
