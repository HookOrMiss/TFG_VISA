"""Driver concreto para osciloscopios Keysight/Agilent InfiniiVision 2000 X-Series."""

from __future__ import annotations

import logging

from core.exceptions import VisaCommunicationError

from .oscilloscope import OscilloscopeInstrument


class Keysight2000XOscilloscope(OscilloscopeInstrument):
    """Driver mínimo para medidas automáticas básicas sobre serie 2000 X."""

    MODEL_HINTS = ("2000 x", "2000x", "dsox2", "msox2", "dso-x 2004a", "my59124357")

    def __init__(self, session: object, resource_name: str, idn: str, logger: logging.Logger):
        super().__init__(session=session, resource_name=resource_name, idn=idn, instrument_type="oscilloscope")
        self.logger = logger

    def identify(self) -> str:
        response = super().identify()
        self.idn = response
        return response

    def autoscale(self) -> None:
        self._write_checked(":AUToscale")
        self.logger.info("Keysight 2000X | Autoscale ejecutado")

    def run(self) -> None:
        self._write_checked(":RUN")
        self.logger.info("Keysight 2000X | RUN")

    def stop(self) -> None:
        self._write_checked(":STOP")
        self.logger.info("Keysight 2000X | STOP")

    def single(self) -> None:
        self._write_checked(":SINGle")
        self.logger.info("Keysight 2000X | SINGLE")

    def measure_frequency(self, channel: int = 1) -> float:
        self._set_measure_source(channel)
        return self._query_float(":MEASure:FREQuency?")

    def measure_vpp(self, channel: int = 1) -> float:
        self._set_measure_source(channel)
        return self._query_float(":MEASure:VPP?")

    def measure_vrms(self, channel: int = 1) -> float:
        self._set_measure_source(channel)
        return self._query_float(":MEASure:VRMS?")

    def measure_mean(self, channel: int = 1) -> float:
        self._set_measure_source(channel)
        return self._query_float(":MEASure:VAVerage?")

    def measure_offset(self, channel: int = 1) -> float:
        self._set_measure_source(channel)
        vtop = self._query_float(":MEASure:VTOP?")
        vbase = self._query_float(":MEASure:VBASe?")
        return (vtop + vbase) / 2.0

    def acquire_voltage_samples(self, channel: int = 1, num_samples: int = 100) -> list[float]:
        """Lee muestras reales de tensión desde la memoria de waveform del osciloscopio.

        Esto evita hacer medidas SCPI automáticas repetidas (media/Vpp/etc.), que no
        representan puntos sucesivos de la onda. El escalado sigue el preámbulo
        estándar de Keysight InfiniiVision: V = (raw - y_reference) * y_increment + y_origin.
        """
        if num_samples <= 0:
            raise ValueError("num_samples debe ser > 0")

        channel_str = self._normalize_channel(channel)
        points = int(num_samples)
        self._write_checked(f":WAVeform:SOURce {channel_str}")
        self._write_checked(":WAVeform:FORMat BYTE")
        self._write_checked(f":WAVeform:POINts {points}")
        preamble = self.query(":WAVeform:PREamble?")
        y_increment, y_origin, y_reference = self._parse_waveform_preamble(preamble)

        raw_values = self._query_waveform_byte_values()
        if not raw_values:
            return []
        return [((float(raw) - y_reference) * y_increment) + y_origin for raw in raw_values[:points]]

    def get_error(self) -> str:
        try:
            return self.query(":SYSTem:ERRor?")
        except Exception as exc:
            raise VisaCommunicationError(f"Keysight 2000X: error consultando errores: {exc}") from exc

    def _set_measure_source(self, channel: int) -> None:
        channel_str = self._normalize_channel(channel)
        # Validar en laboratorio si algún modelo requiere SOURCE1 en lugar de CHAN1.
        self._write_checked(f":MEASure:SOURce {channel_str}")

    @staticmethod
    def _normalize_channel(channel: int) -> str:
        if channel < 1:
            raise ValueError("El canal debe ser >= 1")
        return f"CHANnel{channel}"

    def _query_float(self, command: str) -> float:
        try:
            response = self.query(command)
            value = float(str(response).split(",")[0])
            self.logger.debug("Keysight 2000X | %s -> %s", command, value)
            return value
        except Exception as exc:
            raise VisaCommunicationError(f"Keysight 2000X: error ejecutando '{command}': {exc}") from exc

    def _query_waveform_byte_values(self) -> list[float]:
        try:
            if hasattr(self.session, "query_binary_values"):
                values = self.session.query_binary_values(
                    ":WAVeform:DATA?",
                    datatype="B",
                    container=list,
                    is_big_endian=False,
                )
                return [float(value) for value in values]

            # Fallback para backends simples/mock que no implementen binario.
            response = self.query(":WAVeform:DATA?")
            return [float(part) for part in response.replace("\n", "").split(",") if part.strip()]
        except Exception as exc:
            raise VisaCommunicationError(f"Keysight 2000X: error leyendo waveform: {exc}") from exc

    @staticmethod
    def _parse_waveform_preamble(preamble: str) -> tuple[float, float, float]:
        try:
            parts = [part.strip() for part in str(preamble).split(",")]
            if len(parts) < 10:
                raise ValueError(f"preámbulo incompleto: {preamble}")
            y_increment = float(parts[7])
            y_origin = float(parts[8])
            y_reference = float(parts[9])
            return y_increment, y_origin, y_reference
        except Exception as exc:
            raise VisaCommunicationError(f"Keysight 2000X: preámbulo waveform inválido: {exc}") from exc

    def _write_checked(self, command: str) -> None:
        try:
            self.write(command)
        except Exception as exc:
            raise VisaCommunicationError(f"Keysight 2000X: error enviando '{command}': {exc}") from exc
