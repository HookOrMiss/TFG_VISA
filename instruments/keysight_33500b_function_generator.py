"""Driver concreto para generadores de funciones Keysight 33500B."""

from __future__ import annotations

import logging

from core.exceptions import VisaCommunicationError

from .function_generator import FunctionGeneratorInstrument


class Keysight33500BFunctionGenerator(FunctionGeneratorInstrument):
    """Driver mínimo real para Keysight 33500B Series."""

    MODEL_HINTS = ("33500b", "335", "waveform generator", "function/arbitrary waveform generator")
    WAVEFORM_ALIASES = {
        "SIN": "SIN",
        "SINE": "SIN",
        "SINUSOID": "SIN",
        "SINUSOIDE": "SIN",
        "SQU": "SQU",
        "SQUARE": "SQU",
        "TRI": "TRI",
        "TRIANGLE": "TRI",
        "RAMP": "RAMP",
        "PULS": "PULS",
        "PULSE": "PULS",
        "NOIS": "NOIS",
        "NOISE": "NOIS",
        "DC": "DC",
    }

    def __init__(self, session: object, resource_name: str, idn: str, logger: logging.Logger):
        super().__init__(session=session, resource_name=resource_name, idn=idn, instrument_type="function_generator")
        self.logger = logger
        self.channel = 1

    def identify(self) -> str:
        response = super().identify()
        self.idn = response
        return response

    def set_waveform(self, waveform: str) -> None:
        requested = str(waveform).strip().upper()
        normalized = self.WAVEFORM_ALIASES.get(requested)
        if normalized is None:
            raise ValueError(f"Forma de onda no soportada para 33500B: {waveform}")
        self._write_checked(f"SOUR{self.channel}:FUNC {normalized}")
        self.logger.info("Keysight 33500B | CH%d | Waveform: %s (%s)", self.channel, requested, normalized)

    def set_channel(self, channel: int) -> None:
        if int(channel) not in {1, 2}:
            raise ValueError("El canal del 33500B debe ser 1 o 2")
        self.channel = int(channel)

    def set_output_load(self, load: str | float) -> None:
        normalized = self._normalize_output_load(load)
        self._write_checked(f"OUTP{self.channel}:LOAD {normalized}")
        self.logger.info("Keysight 33500B | CH%d | Output load: %s", self.channel, normalized)

    def set_frequency(self, hz: float) -> None:
        self._write_checked(f"SOUR{self.channel}:FREQ {float(hz)}")
        self.logger.info("Keysight 33500B | CH%d | Frequency: %.6g Hz", self.channel, hz)

    def set_amplitude(self, volts: float) -> None:
        self._write_checked(f"SOUR{self.channel}:VOLT {float(volts)}")
        self.logger.info("Keysight 33500B | CH%d | Amplitude: %.6g Vpp", self.channel, volts)

    def set_offset(self, volts: float) -> None:
        self._write_checked(f"SOUR{self.channel}:VOLT:OFFS {float(volts)}")
        self.logger.info("Keysight 33500B | CH%d | Offset: %.6g V", self.channel, volts)

    def set_phase(self, degrees: float) -> None:
        self._write_checked(f"SOUR{self.channel}:PHAS {float(degrees)}")
        self.logger.info("Keysight 33500B | CH%d | Phase: %.6g deg", self.channel, degrees)

    def set_square_duty_cycle(self, percent: float) -> None:
        self._write_checked(f"SOUR{self.channel}:FUNC:SQU:DCYC {float(percent)}")
        self.logger.info("Keysight 33500B | CH%d | Square duty cycle: %.6g %%", self.channel, percent)

    def set_ramp_symmetry(self, percent: float) -> None:
        self._write_checked(f"SOUR{self.channel}:FUNC:RAMP:SYMM {float(percent)}")
        self.logger.info("Keysight 33500B | CH%d | Ramp symmetry: %.6g %%", self.channel, percent)

    def set_pulse_width(self, seconds: float) -> None:
        self._write_checked(f"SOUR{self.channel}:FUNC:PULS:WIDT {float(seconds)}")
        self.logger.info("Keysight 33500B | CH%d | Pulse width: %.6g s", self.channel, seconds)

    def set_pulse_lead_edge(self, seconds: float) -> None:
        self._write_checked(f"SOUR{self.channel}:FUNC:PULS:TRAN:LEAD {float(seconds)}")
        self.logger.info("Keysight 33500B | CH%d | Pulse lead edge: %.6g s", self.channel, seconds)

    def set_pulse_trail_edge(self, seconds: float) -> None:
        self._write_checked(f"SOUR{self.channel}:FUNC:PULS:TRAN:TRA {float(seconds)}")
        self.logger.info("Keysight 33500B | CH%d | Pulse trail edge: %.6g s", self.channel, seconds)

    def output_on(self) -> None:
        self._write_checked(f"OUTP{self.channel} ON")
        self.logger.info("Keysight 33500B | CH%d | Output ON", self.channel)

    def output_off(self) -> None:
        self._write_checked(f"OUTP{self.channel} OFF")
        self.logger.info("Keysight 33500B | CH%d | Output OFF", self.channel)

    def _write_checked(self, command: str) -> None:
        try:
            self.write(command)
        except Exception as exc:
            raise VisaCommunicationError(f"Keysight 33500B: error enviando '{command}': {exc}") from exc

    @staticmethod
    def _normalize_output_load(load: str | float) -> str:
        text = str(load).strip().upper().replace("Ω", "OHM").replace(" ", "")
        if text in {"INF", "INFINITY", "HIGHZ", "HIGH-Z", "HIGH-Z/INF", "HIGHZ/INF", "HIZ", "HZ", "1MOHM", "1M", "1MEG"}:
            return "INF"
        if text in {"50", "50.0", "50OHM", "50OHMS"}:
            return "50"
        try:
            value = float(text)
        except ValueError as exc:
            raise ValueError("Carga de salida inválida. Usa High-Z/INF o 50 Ω") from exc
        if abs(value - 50.0) < 1e-9:
            return "50"
        raise ValueError("Carga de salida inválida. Usa High-Z/INF o 50 Ω")
