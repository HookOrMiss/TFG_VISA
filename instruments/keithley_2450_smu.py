"""Driver concreto para Keithley 2450 SourceMeter tratado como SMU.

Implementación mínima y prudente basada en SCPI razonable de Keithley/Tektronix.
Algunos comandos/estados deben validarse en laboratorio con el instrumento real.
"""

from __future__ import annotations

import logging

from core.exceptions import VisaCommunicationError

from .smu import SmuInstrument


class Keithley2450SMU(SmuInstrument):
    """Driver mínimo real para Keithley 2450 SourceMeter."""

    MODEL_TOKENS = ("2450", "sourceMeter".lower())

    def __init__(self, session: object, resource_name: str, idn: str, logger: logging.Logger):
        super().__init__(session=session, resource_name=resource_name, idn=idn, instrument_type="smu")
        self.logger = logger

    def identify(self) -> str:
        response = super().identify()
        self.idn = response
        return response

    def reset(self) -> None:
        self._write_checked("*RST")
        self.logger.info("Keithley 2450 | Reset enviado")

    def set_source_voltage(self, volts: float) -> None:
        self._write_checked("SOUR:FUNC VOLT")
        self._write_checked(f"SOUR:VOLT {float(volts)}")
        self.logger.info("Keithley 2450 | Source voltage: %.6g V", volts)

    def set_source_current(self, amps: float) -> None:
        self._write_checked("SOUR:FUNC CURR")
        self._write_checked(f"SOUR:CURR {float(amps)}")
        self.logger.info("Keithley 2450 | Source current: %.6g A", amps)

    def set_current_limit(self, amps: float) -> None:
        self._write_checked(f"SENS:CURR:PROT {float(amps)}")
        self.logger.info("Keithley 2450 | Current limit: %.6g A", amps)

    def set_voltage_limit(self, volts: float) -> None:
        self._write_checked(f"SENS:VOLT:PROT {float(volts)}")
        self.logger.info("Keithley 2450 | Voltage limit: %.6g V", volts)

    def measure_voltage(self) -> float:
        # Validar en laboratorio si conviene usar READ? según configuración interna.
        return self._query_float("MEAS:VOLT?")

    def measure_current(self) -> float:
        return self._query_float("MEAS:CURR?")

    def output_on(self) -> None:
        self._write_checked("OUTP ON")
        self.logger.info("Keithley 2450 | Salida activada")

    def output_off(self) -> None:
        self._write_checked("OUTP OFF")
        self.logger.info("Keithley 2450 | Salida desactivada")

    def _query_float(self, command: str) -> float:
        try:
            response = self.query(command)
            value = float(str(response).split(",")[0])
            self.logger.debug("Keithley 2450 | %s -> %s", command, value)
            return value
        except Exception as exc:
            raise VisaCommunicationError(f"Keithley 2450: error ejecutando '{command}': {exc}") from exc

    def _write_checked(self, command: str) -> None:
        try:
            self.write(command)
        except Exception as exc:
            raise VisaCommunicationError(f"Keithley 2450: error enviando '{command}': {exc}") from exc
