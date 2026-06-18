"""Driver concreto para Keithley 2280S-60-3.

Implementación prudente basada en SCPI estándar razonable para fuentes Keithley.
Algunos comandos deberían validarse en laboratorio con el equipo real y su manual.
"""

from __future__ import annotations

import logging
import re

from core.exceptions import VisaCommunicationError

from .power_supply import PowerSupplyInstrument


class Keithley2280SPowerSupply(PowerSupplyInstrument):
    """Driver mínimo real para la fuente Keithley 2280S-60-3."""

    MODEL_TOKENS = ("2280s-60-3", "2280s", "2280s-32-6", "model 2280s-32-6", "44557501")

    def __init__(self, session: object, resource_name: str, idn: str, logger: logging.Logger):
        super().__init__(session=session, resource_name=resource_name, idn=idn, instrument_type="power_supply")
        self.logger = logger

    def identify(self) -> str:
        response = super().identify()
        self.idn = response
        return response

    def set_voltage(self, volts: float) -> None:
        self._write_checked(f"VOLT {float(volts)}")
        self.logger.info("Keithley 2280S | Voltaje programado: %.6g V", volts)

    def set_current_limit(self, amps: float) -> None:
        self._write_checked(f"CURR {float(amps)}")
        self.logger.info("Keithley 2280S | Límite de corriente: %.6g A", amps)

    def output_on(self) -> None:
        self._write_checked("OUTP ON")
        self.logger.info("Keithley 2280S | Salida activada")

    def output_off(self) -> None:
        self._write_checked("OUTP OFF")
        self.logger.info("Keithley 2280S | Salida desactivada")

    def measure_voltage(self) -> float:
        # Validar en laboratorio si el equipo requiere una variante más específica
        # como MEAS:VOLT? o MEAS:VOLT:DC?.
        return self._query_measurement_value("MEAS:VOLT?", expected_unit="V")

    def measure_current(self) -> float:
        return self._query_measurement_value("MEAS:CURR?", expected_unit="A")

    def _query_measurement_value(self, command: str, expected_unit: str) -> float:
        try:
            response = self.query(command)
            value = self._parse_measurement_response(response, expected_unit=expected_unit)
            self.logger.debug("Keithley 2280S | %s -> %s %s", command, value, expected_unit)
            return value
        except Exception as exc:
            raise VisaCommunicationError(f"Keithley 2280S: error ejecutando '{command}': {exc}") from exc

    @staticmethod
    def _parse_measurement_response(response: str, expected_unit: str) -> float:
        """Extrae una medida de respuestas simples o compuestas del 2280S.

        El equipo puede responder a ``MEAS:VOLT?`` / ``MEAS:CURR?`` con una trama
        compuesta como ``+1.001E-03A,+1.000E+00V,+2.8E+02s``. En ese caso se
        selecciona el token con la unidad solicitada y se convierte a unidades SI
        base: voltios para V y amperios para A.
        """
        expected = expected_unit.strip().upper()
        text = str(response).strip()

        unit_pattern = r"([+-]?\d+(?:\.\d*)?|[+-]?\.\d+)(?:[eE][+-]?\d+)?\s*(MA|UA|NA|A|MV|UV|NV|V)\b"
        for match in re.finditer(unit_pattern, text, flags=re.IGNORECASE):
            token = match.group(0).strip()
            unit = match.group(2).upper()
            if unit.endswith(expected):
                number = re.match(r"([+-]?\d+(?:\.\d*)?|[+-]?\.\d+)(?:[eE][+-]?\d+)?", token, flags=re.IGNORECASE)
                if number is None:
                    continue
                value = float(number.group(0))
                return Keithley2280SPowerSupply._convert_unit(value, unit)

        # Respuesta simple sin unidad: se asume que ya viene en la unidad pedida.
        return float(text)

    @staticmethod
    def _convert_unit(value: float, unit: str) -> float:
        normalized = unit.upper()
        scale = {
            "V": 1.0,
            "MV": 1e-3,
            "UV": 1e-6,
            "NV": 1e-9,
            "A": 1.0,
            "MA": 1e-3,
            "UA": 1e-6,
            "NA": 1e-9,
        }.get(normalized)
        if scale is None:
            raise ValueError(f"Unidad no soportada en respuesta Keithley 2280S: {unit}")
        return value * scale

    def _write_checked(self, command: str) -> None:
        try:
            self.write(command)
        except Exception as exc:
            raise VisaCommunicationError(f"Keithley 2280S: error enviando '{command}': {exc}") from exc
