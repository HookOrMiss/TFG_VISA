"""Secuencias de automatización genéricas desacopladas de SCPI/hardware."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, Protocol

from data.csv_logger import CsvDataLogger


class SequenceExecutionError(RuntimeError):
    """Error de ejecución de secuencias de automatización."""


class PowerSupplyAutomationPort(Protocol):
    def set_voltage(self, volts: float) -> None: ...

    def output_on(self) -> None: ...

    def output_off(self) -> None: ...

    def measure_voltage(self) -> float: ...

    def measure_current(self) -> float: ...


class MultimeterAutomationPort(Protocol):
    def measure_voltage_dc(self) -> float: ...

    def measure_current_dc(self) -> float: ...

    def measure_resistance(self) -> float: ...


class FunctionGeneratorAutomationPort(Protocol):
    def set_channel(self, channel: int) -> None: ...

    def set_waveform(self, waveform: str) -> None: ...

    def set_frequency(self, hz: float) -> None: ...

    def set_amplitude(self, volts: float) -> None: ...

    def set_offset(self, volts: float) -> None: ...

    def output_on(self) -> None: ...

    def output_off(self) -> None: ...


class SmuAutomationPort(Protocol):
    def set_source_voltage(self, volts: float) -> None: ...

    def set_current_limit(self, amps: float) -> None: ...

    def output_on(self) -> None: ...

    def output_off(self) -> None: ...

    def measure_voltage(self) -> float: ...

    def measure_current(self) -> float: ...


class OscilloscopeAutomationPort(Protocol):
    def measure_frequency(self, channel: int = 1) -> float: ...

    def measure_vpp(self, channel: int = 1) -> float: ...

    def measure_vrms(self, channel: int = 1) -> float: ...

    def measure_mean(self, channel: int = 1) -> float: ...

    def measure_offset(self, channel: int = 1) -> float: ...

    def acquire_voltage_samples(self, channel: int = 1, num_samples: int = 100) -> list[float]: ...


@dataclass
class SequenceStep:
    name: str
    action: str
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class AutomationSequenceDefinition:
    """Definición declarativa simple (útil para GUI futura)."""

    name: str
    steps: list[SequenceStep] = field(default_factory=list)

    def add_step(self, step: SequenceStep) -> None:
        self.steps.append(step)


class AutomationSequence(AutomationSequenceDefinition):
    """Alias de compatibilidad hacia atrás con el esqueleto inicial."""


class BaseAutomationSequence(ABC):
    def __init__(self, name: str, logger: logging.Logger, csv_logger: CsvDataLogger | None = None):
        self.name = name
        self.logger = logger
        self.csv_logger = csv_logger

    def run(self) -> list[dict[str, Any]]:
        self.logger.info("Iniciando secuencia: %s", self.name)
        rows = self._run_impl()
        if self.csv_logger is not None and rows:
            self.csv_logger.write_rows(rows)
            self.logger.info("Datos de secuencia '%s' exportados a CSV (%d filas)", self.name, len(rows))
        self.logger.info("Secuencia finalizada: %s", self.name)
        return rows

    @abstractmethod
    def _run_impl(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    @staticmethod
    def _timestamp() -> str:
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _safe_optional_measure(callable_obj: callable) -> float | None:
        try:
            value = callable_obj()
            return float(value)
        except (AttributeError, NotImplementedError, TypeError, ValueError):
            return None


def _float_sweep(start: float, stop: float, step: float) -> list[float]:
    if step == 0:
        raise SequenceExecutionError("El paso no puede ser 0")

    direction = 1 if stop >= start else -1
    if (step > 0 and direction < 0) or (step < 0 and direction > 0):
        raise SequenceExecutionError("El signo del paso no coincide con el rango de barrido")

    values: list[float] = []
    current = start
    if direction > 0:
        while current <= stop + 1e-12:
            values.append(round(current, 12))
            current += step
    else:
        while current >= stop - 1e-12:
            values.append(round(current, 12))
            current += step
    return values


@dataclass
class VoltageSweepConfig:
    start_voltage: float
    end_voltage: float
    step_voltage: float
    wait_s: float = 0.0
    enable_output_on_start: bool = True
    disable_output_on_finish: bool = True


class VoltageSweepSequence(BaseAutomationSequence):
    FIELDNAMES = ["step", "timestamp", "elapsed_time_s", "set_voltage", "measured_voltage", "measured_current"]

    def __init__(
        self,
        instrument: PowerSupplyAutomationPort,
        config: VoltageSweepConfig,
        logger: logging.Logger,
        csv_path: Path | None = None,
    ):
        csv_logger = CsvDataLogger(csv_path, fieldnames=self.FIELDNAMES) if csv_path else None
        super().__init__(name="VoltageSweepSequence", logger=logger, csv_logger=csv_logger)
        self.instrument = instrument
        self.config = config

    def _run_impl(self) -> list[dict[str, Any]]:
        values = _float_sweep(self.config.start_voltage, self.config.end_voltage, self.config.step_voltage)
        rows: list[dict[str, Any]] = []
        start_time = time.time()

        if self.config.enable_output_on_start:
            self.instrument.output_on()

        try:
            for idx, set_voltage in enumerate(values, start=1):
                self.instrument.set_voltage(set_voltage)
                if self.config.wait_s > 0:
                    time.sleep(self.config.wait_s)

                measured_voltage = self._safe_optional_measure(self.instrument.measure_voltage)
                measured_current = self._safe_optional_measure(self.instrument.measure_current)
                elapsed_time_s = time.time() - start_time
                row = {
                    "step": idx,
                    "timestamp": self._timestamp(),
                    "elapsed_time_s": round(elapsed_time_s, 6),
                    "set_voltage": float(set_voltage),
                    "measured_voltage": measured_voltage,
                    "measured_current": measured_current,
                }
                rows.append(row)
                self.logger.info(
                    "Barrido fuente | paso=%d/%d | t=%.3fs | V_set=%.6g V | V_meas=%s V | I_meas=%s A",
                    idx,
                    len(values),
                    elapsed_time_s,
                    float(set_voltage),
                    "-" if measured_voltage is None else f"{measured_voltage:.6g}",
                    "-" if measured_current is None else f"{measured_current:.6g}",
                )
        finally:
            if self.config.disable_output_on_finish:
                self.instrument.output_off()

        return rows


@dataclass
class PeriodicMeasurementConfig:
    mode: Literal["voltage_dc", "current_dc", "resistance"]
    interval_s: float
    num_samples: int | None = None
    duration_s: float | None = None

    def validate(self) -> None:
        if self.interval_s < 0:
            raise SequenceExecutionError("interval_s no puede ser negativo")
        if self.num_samples is None and self.duration_s is None:
            raise SequenceExecutionError("Debes indicar num_samples o duration_s")
        if self.num_samples is not None and self.num_samples <= 0:
            raise SequenceExecutionError("num_samples debe ser > 0")
        if self.duration_s is not None and self.duration_s <= 0:
            raise SequenceExecutionError("duration_s debe ser > 0")


class PeriodicMeasurementSequence(BaseAutomationSequence):
    FIELDNAMES = ["sample", "timestamp", "mode", "value"]

    def __init__(
        self,
        instrument: MultimeterAutomationPort,
        config: PeriodicMeasurementConfig,
        logger: logging.Logger,
        csv_path: Path | None = None,
    ):
        csv_logger = CsvDataLogger(csv_path, fieldnames=self.FIELDNAMES) if csv_path else None
        super().__init__(name="PeriodicMeasurementSequence", logger=logger, csv_logger=csv_logger)
        self.instrument = instrument
        self.config = config

    def _run_impl(self) -> list[dict[str, Any]]:
        self.config.validate()

        measure_map: dict[str, callable] = {
            "voltage_dc": self.instrument.measure_voltage_dc,
            "current_dc": self.instrument.measure_current_dc,
            "resistance": self.instrument.measure_resistance,
        }
        measure_fn = measure_map[self.config.mode]

        rows: list[dict[str, Any]] = []
        start_time = time.time()
        sample_idx = 0

        while True:
            sample_idx += 1
            value = float(measure_fn())
            rows.append(
                {
                    "sample": sample_idx,
                    "timestamp": self._timestamp(),
                    "mode": self.config.mode,
                    "value": value,
                }
            )

            if self.config.num_samples is not None and sample_idx >= self.config.num_samples:
                break
            if self.config.duration_s is not None and (time.time() - start_time) >= self.config.duration_s:
                break
            if self.config.interval_s > 0:
                time.sleep(self.config.interval_s)

        return rows


@dataclass
class FrequencySweepConfig:
    waveform: str
    start_frequency: float
    end_frequency: float
    step_frequency: float
    amplitude: float
    offset: float
    channel: int = 1
    wait_s: float = 0.0
    enable_output_on_start: bool = True
    disable_output_on_finish: bool = True

    def validate(self) -> None:
        if self.channel not in {1, 2}:
            raise SequenceExecutionError("El canal del generador debe ser 1 o 2")


class FrequencySweepSequence(BaseAutomationSequence):
    FIELDNAMES = ["step", "timestamp", "waveform", "set_frequency", "set_amplitude", "set_offset"]

    def __init__(
        self,
        instrument: FunctionGeneratorAutomationPort,
        config: FrequencySweepConfig,
        logger: logging.Logger,
        csv_path: Path | None = None,
    ):
        csv_logger = CsvDataLogger(csv_path, fieldnames=self.FIELDNAMES) if csv_path else None
        super().__init__(name="FrequencySweepSequence", logger=logger, csv_logger=csv_logger)
        self.instrument = instrument
        self.config = config

    def _run_impl(self) -> list[dict[str, Any]]:
        self.config.validate()
        freq_values = _float_sweep(
            self.config.start_frequency,
            self.config.end_frequency,
            self.config.step_frequency,
        )
        rows: list[dict[str, Any]] = []

        if hasattr(self.instrument, "set_channel"):
            self.instrument.set_channel(self.config.channel)
        self.instrument.set_waveform(self.config.waveform)
        self.instrument.set_amplitude(self.config.amplitude)
        self.instrument.set_offset(self.config.offset)

        if self.config.enable_output_on_start:
            self.instrument.output_on()

        try:
            for idx, freq in enumerate(freq_values, start=1):
                self.instrument.set_frequency(freq)
                if self.config.wait_s > 0:
                    time.sleep(self.config.wait_s)

                rows.append(
                    {
                        "step": idx,
                        "timestamp": self._timestamp(),
                        "waveform": self.config.waveform,
                        "set_frequency": float(freq),
                        "set_amplitude": float(self.config.amplitude),
                        "set_offset": float(self.config.offset),
                    }
                )
        finally:
            if self.config.disable_output_on_finish:
                self.instrument.output_off()

        return rows


@dataclass
class SmuVoltageSweepConfig:
    start_voltage: float
    end_voltage: float
    step_voltage: float
    current_limit: float
    wait_s: float = 0.0
    enable_output_on_start: bool = True
    disable_output_on_finish: bool = True


class SmuVoltageSweepSequence(BaseAutomationSequence):
    FIELDNAMES = ["step", "timestamp", "set_voltage", "measured_voltage", "measured_current"]

    def __init__(
        self,
        instrument: SmuAutomationPort,
        config: SmuVoltageSweepConfig,
        logger: logging.Logger,
        csv_path: Path | None = None,
    ):
        csv_logger = CsvDataLogger(csv_path, fieldnames=self.FIELDNAMES) if csv_path else None
        super().__init__(name="SmuVoltageSweepSequence", logger=logger, csv_logger=csv_logger)
        self.instrument = instrument
        self.config = config

    def _run_impl(self) -> list[dict[str, Any]]:
        values = _float_sweep(self.config.start_voltage, self.config.end_voltage, self.config.step_voltage)
        rows: list[dict[str, Any]] = []

        self.instrument.set_current_limit(self.config.current_limit)
        if self.config.enable_output_on_start:
            self.instrument.output_on()

        try:
            for idx, set_voltage in enumerate(values, start=1):
                self.instrument.set_source_voltage(set_voltage)
                if self.config.wait_s > 0:
                    time.sleep(self.config.wait_s)

                rows.append(
                    {
                        "step": idx,
                        "timestamp": self._timestamp(),
                        "set_voltage": float(set_voltage),
                        "measured_voltage": self._safe_optional_measure(self.instrument.measure_voltage),
                        "measured_current": self._safe_optional_measure(self.instrument.measure_current),
                    }
                )
        finally:
            if self.config.disable_output_on_finish:
                self.instrument.output_off()

        return rows


@dataclass
class OscilloscopeMeasurementConfig:
    channel: int
    num_samples: int
    acquisition_mode: Literal["manual", "auto"] = "manual"
    interval_s: float | None = None

    def validate(self) -> None:
        if self.channel < 1:
            raise SequenceExecutionError("channel debe ser >= 1")
        if self.num_samples <= 0:
            raise SequenceExecutionError("num_samples debe ser > 0")
        if self.acquisition_mode not in {"manual", "auto"}:
            raise SequenceExecutionError("acquisition_mode debe ser 'manual' o 'auto'")
        if self.acquisition_mode == "manual":
            if self.interval_s is None:
                raise SequenceExecutionError("interval_s es obligatorio en modo manual")
            if self.interval_s < 0:
                raise SequenceExecutionError("interval_s no puede ser negativo")

class OscilloscopeMeasurementSequence(BaseAutomationSequence):
    FIELDNAMES = [
        "row_type",
        "sample",
        "timestamp",
        "channel",
        "acquisition_mode",
        "interval_s",
        "frequency_hz",
        "vpp_v",
        "vrms_v",
        "offset_v",
        "mean_v",
        "voltage_v",
    ]

    def __init__(
        self,
        instrument: OscilloscopeAutomationPort,
        config: OscilloscopeMeasurementConfig,
        logger: logging.Logger,
        csv_path: Path | None = None,
    ):
        csv_logger = CsvDataLogger(csv_path, fieldnames=self.FIELDNAMES) if csv_path else None
        super().__init__(name="OscilloscopeMeasurementSequence", logger=logger, csv_logger=csv_logger)
        self.instrument = instrument
        self.config = config

    def _run_impl(self) -> list[dict[str, Any]]:
        self.config.validate()

        interval_s = self.config.interval_s or 0.0
        initial_frequency_hz: float | None = None
        if self.config.acquisition_mode == "auto":
            try:
                initial_frequency_hz = float(self.instrument.measure_frequency(self.config.channel))
            except Exception as exc:
                raise SequenceExecutionError(f"No se pudo medir la frecuencia para calcular el intervalo automático: {exc}") from exc
            if initial_frequency_hz <= 0:
                raise SequenceExecutionError("La frecuencia medida debe ser > 0 para calcular el intervalo automático")
            interval_s = 1.0 / (initial_frequency_hz * float(self.config.num_samples))
            self.logger.info(
                "Osciloscopio auto-intervalo | CH%d | f=%.6g Hz | muestras=%d | intervalo=%.6g s",
                self.config.channel,
                initial_frequency_hz,
                self.config.num_samples,
                interval_s,
            )

        summary_frequency_hz = initial_frequency_hz
        if summary_frequency_hz is None:
            summary_frequency_hz = self._safe_optional_measure(lambda: self.instrument.measure_frequency(self.config.channel))
        summary_vpp_v = self._safe_optional_measure(lambda: self.instrument.measure_vpp(self.config.channel))
        summary_vrms_v = self._safe_optional_measure(lambda: self.instrument.measure_vrms(self.config.channel))
        summary_offset_v = self._safe_optional_measure(lambda: self.instrument.measure_offset(self.config.channel))
        summary_mean_v = self._safe_optional_measure(lambda: self.instrument.measure_mean(self.config.channel))

        voltage_samples = self._acquire_voltage_samples()

        rows: list[dict[str, Any]] = [
            {
                "row_type": "summary",
                "sample": 0,
                "timestamp": self._timestamp(),
                "channel": self.config.channel,
                "acquisition_mode": self.config.acquisition_mode,
                "interval_s": interval_s,
                "frequency_hz": summary_frequency_hz,
                "vpp_v": summary_vpp_v,
                "vrms_v": summary_vrms_v,
                "offset_v": summary_offset_v,
                "mean_v": summary_mean_v,
                "voltage_v": None,
            }
        ]

        for sample_idx in range(1, self.config.num_samples + 1):
            if voltage_samples is not None and sample_idx <= len(voltage_samples):
                voltage_v = voltage_samples[sample_idx - 1]
            else:
                voltage_v = self._measure_voltage_sample()
            rows.append(
                {
                    "row_type": "sample",
                    "sample": sample_idx,
                    "timestamp": self._timestamp(),
                    "channel": self.config.channel,
                    "acquisition_mode": self.config.acquisition_mode,
                    "interval_s": interval_s,
                    "frequency_hz": None,
                    "vpp_v": None,
                    "vrms_v": None,
                    "offset_v": None,
                    "mean_v": None,
                    "voltage_v": voltage_v,
                }
            )
            if sample_idx < self.config.num_samples and interval_s > 0:
                time.sleep(interval_s)

        return rows

    def _acquire_voltage_samples(self) -> list[float] | None:
        if not hasattr(self.instrument, "acquire_voltage_samples"):
            return None
        try:
            samples = self.instrument.acquire_voltage_samples(self.config.channel, self.config.num_samples)
            values = [float(value) for value in samples]
        except Exception as exc:
            self.logger.warning("No se pudieron leer muestras de waveform del osciloscopio; usando fallback: %s", exc)
            return None
        if not values:
            return None
        return values[: self.config.num_samples]

    def _measure_voltage_sample(self) -> float | None:
        if hasattr(self.instrument, "measure_voltage_sample"):
            return self._safe_optional_measure(lambda: self.instrument.measure_voltage_sample(self.config.channel))
        return self._safe_optional_measure(lambda: self.instrument.measure_mean(self.config.channel))
