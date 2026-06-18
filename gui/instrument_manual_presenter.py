"""Presenter de control manual de instrumentos para la vista Tkinter.

Desacopla la UI de la lógica de operación/manual y añade fallback mock.
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable


class _MockPowerSupplyManual:
    def __init__(self) -> None:
        self.voltage = 0.0
        self.current_limit = 1.0
        self.output_enabled = False

    def set_voltage(self, volts: float) -> None:
        self.voltage = float(volts)

    def set_current_limit(self, amps: float) -> None:
        self.current_limit = float(amps)

    def output_on(self) -> None:
        self.output_enabled = True

    def output_off(self) -> None:
        self.output_enabled = False

    def measure_voltage(self) -> float:
        return self.voltage if self.output_enabled else 0.0

    def measure_current(self) -> float:
        if not self.output_enabled:
            return 0.0
        return min(self.current_limit, self.voltage / 10.0)


class _MockMultimeterManual:
    def __init__(self) -> None:
        self._v = 1.0
        self._i = 0.1
        self._r = 100.0

    def measure_voltage_dc(self) -> float:
        self._v += 0.1
        return self._v

    def measure_current_dc(self) -> float:
        self._i += 0.01
        return self._i

    def measure_resistance(self) -> float:
        self._r += 1.0
        return self._r


class _MockFunctionGeneratorManual:
    def __init__(self) -> None:
        self.waveform = "SINE"
        self.channel = 1
        self.output_load = "INF"
        self.frequency = 1_000.0
        self.amplitude = 1.0
        self.offset = 0.0
        self.phase = 0.0
        self.square_duty_cycle = 50.0
        self.ramp_symmetry = 100.0
        self.pulse_width = 0.001
        self.pulse_lead_edge = 1e-9
        self.pulse_trail_edge = 1e-9
        self.output_enabled = False

    def set_waveform(self, waveform: str) -> None:
        self.waveform = waveform

    def set_channel(self, channel: int) -> None:
        self.channel = int(channel)

    def set_output_load(self, load: str | float) -> None:
        self.output_load = str(load)

    def set_frequency(self, hz: float) -> None:
        self.frequency = float(hz)

    def set_amplitude(self, volts: float) -> None:
        self.amplitude = float(volts)

    def set_offset(self, volts: float) -> None:
        self.offset = float(volts)

    def set_phase(self, degrees: float) -> None:
        self.phase = float(degrees)

    def set_square_duty_cycle(self, percent: float) -> None:
        self.square_duty_cycle = float(percent)

    def set_ramp_symmetry(self, percent: float) -> None:
        self.ramp_symmetry = float(percent)

    def set_pulse_width(self, seconds: float) -> None:
        self.pulse_width = float(seconds)

    def set_pulse_lead_edge(self, seconds: float) -> None:
        self.pulse_lead_edge = float(seconds)

    def set_pulse_trail_edge(self, seconds: float) -> None:
        self.pulse_trail_edge = float(seconds)

    def output_on(self) -> None:
        self.output_enabled = True

    def output_off(self) -> None:
        self.output_enabled = False


class _MockSmuManual:
    def __init__(self) -> None:
        self.source_voltage = 0.0
        self.source_current = 0.0
        self.current_limit = 0.01
        self.voltage_limit = 10.0
        self.output_enabled = False

    def set_source_voltage(self, volts: float) -> None:
        self.source_voltage = float(volts)

    def set_source_current(self, amps: float) -> None:
        self.source_current = float(amps)

    def set_current_limit(self, amps: float) -> None:
        self.current_limit = float(amps)

    def set_voltage_limit(self, volts: float) -> None:
        self.voltage_limit = float(volts)

    def output_on(self) -> None:
        self.output_enabled = True

    def output_off(self) -> None:
        self.output_enabled = False

    def measure_voltage(self) -> float:
        return self.source_voltage if self.output_enabled else 0.0

    def measure_current(self) -> float:
        if not self.output_enabled:
            return 0.0
        return min(self.current_limit, abs(self.source_voltage) / 1000.0 + abs(self.source_current))


class _MockOscilloscopeManual:
    def __init__(self) -> None:
        self.running = True
        self.last_channel = 1

    def autoscale(self) -> None:
        return None

    def run(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def single(self) -> None:
        self.running = False

    def measure_frequency(self, channel: int = 1) -> float:
        self.last_channel = channel
        return 1000.0 * channel

    def measure_vpp(self, channel: int = 1) -> float:
        self.last_channel = channel
        return 2.0 * channel

    def measure_vrms(self, channel: int = 1) -> float:
        self.last_channel = channel
        return 0.707 * channel

    def measure_mean(self, channel: int = 1) -> float:
        self.last_channel = channel
        return 0.1 * channel

    def measure_offset(self, channel: int = 1) -> float:
        self.last_channel = channel
        return 0.1 * channel


class InstrumentManualPresenter:
    def __init__(
        self,
        logger: logging.Logger,
        get_context: Callable[[], dict[str, Any]],
        post_to_ui: Callable[[Callable[[], None]], None],
        on_status: Callable[[str], None],
        on_result: Callable[[str], None],
        on_error: Callable[[str], None],
        on_busy_changed: Callable[[bool], None],
    ):
        self.logger = logger
        self.get_context = get_context
        self.post_to_ui = post_to_ui
        self.on_status = on_status
        self.on_result = on_result
        self.on_error = on_error
        self.on_busy_changed = on_busy_changed
        self._cache: dict[str, Any] = {}

    # -------- Fuente --------
    def apply_power_supply_voltage(self, payload: dict[str, Any]) -> None:
        try:
            volts = float(payload["voltage"])
        except (KeyError, TypeError, ValueError):
            self.on_error("Voltaje inválido")
            return

        def operation(instrument: Any) -> str:
            if hasattr(instrument, "set_voltage"):
                instrument.set_voltage(volts)
            elif hasattr(instrument, "write"):
                instrument.write(f"VOLT {volts}")
            else:
                raise RuntimeError("Instrumento no soporta fijar voltaje")
            return f"Voltaje aplicado: {volts} V"

        self._run_async("power_supply", operation, "Aplicando voltaje...")

    def apply_power_supply_current_limit(self, payload: dict[str, Any]) -> None:
        try:
            amps = float(payload["current_limit"])
        except (KeyError, TypeError, ValueError):
            self.on_error("Límite de corriente inválido")
            return

        def operation(instrument: Any) -> str:
            if hasattr(instrument, "set_current_limit"):
                instrument.set_current_limit(amps)
            elif hasattr(instrument, "write"):
                instrument.write(f"CURR {amps}")
            else:
                raise RuntimeError("Instrumento no soporta fijar límite de corriente")
            return f"Límite de corriente aplicado: {amps} A"

        self._run_async("power_supply", operation, "Aplicando límite de corriente...")

    def power_supply_output_on(self) -> None:
        def operation(instrument: Any) -> str:
            if hasattr(instrument, "output_on"):
                instrument.output_on()
            elif hasattr(instrument, "write"):
                instrument.write("OUTP ON")
            else:
                raise RuntimeError("Instrumento no soporta salida ON")
            return "Salida de fuente activada"

        self._run_async("power_supply", operation, "Activando salida...")

    def power_supply_output_off(self) -> None:
        def operation(instrument: Any) -> str:
            if hasattr(instrument, "output_off"):
                instrument.output_off()
            elif hasattr(instrument, "write"):
                instrument.write("OUTP OFF")
            else:
                raise RuntimeError("Instrumento no soporta salida OFF")
            return "Salida de fuente desactivada"

        self._run_async("power_supply", operation, "Desactivando salida...")

    def power_supply_measure_voltage(self) -> None:
        def operation(instrument: Any) -> str:
            if hasattr(instrument, "measure_voltage"):
                value = float(instrument.measure_voltage())
            elif hasattr(instrument, "query"):
                value = float(str(instrument.query("MEAS:VOLT?")).strip())
            else:
                raise RuntimeError("Instrumento no soporta medir tensión")
            return f"Tensión medida: {value:.6g} V"

        self._run_async("power_supply", operation, "Midiendo tensión...")

    def power_supply_measure_current(self) -> None:
        def operation(instrument: Any) -> str:
            if hasattr(instrument, "measure_current"):
                value = float(instrument.measure_current())
            elif hasattr(instrument, "query"):
                value = float(str(instrument.query("MEAS:CURR?")).strip())
            else:
                raise RuntimeError("Instrumento no soporta medir corriente")
            return f"Corriente medida: {value:.6g} A"

        self._run_async("power_supply", operation, "Midiendo corriente...")

    # -------- Multímetro --------
    def multimeter_measure_voltage_dc(self) -> None:
        self._run_multimeter_measure("measure_voltage_dc", "MEAS:VOLT:DC?", "Tensión DC")

    def multimeter_measure_current_dc(self) -> None:
        self._run_multimeter_measure("measure_current_dc", "MEAS:CURR:DC?", "Corriente DC")

    def multimeter_measure_resistance(self) -> None:
        self._run_multimeter_measure("measure_resistance", "MEAS:RES?", "Resistencia")

    # -------- SMU --------
    def smu_set_source_voltage(self, payload: dict[str, Any]) -> None:
        try:
            volts = float(payload["voltage"])
        except (KeyError, TypeError, ValueError):
            self.on_error("Source voltage inválido")
            return

        self._run_async("smu", lambda instrument: self._smu_set_and_message(instrument, "set_source_voltage", volts, "Source voltage aplicado", "V"), "Aplicando source voltage...")

    def smu_set_source_current(self, payload: dict[str, Any]) -> None:
        try:
            amps = float(payload["current"])
        except (KeyError, TypeError, ValueError):
            self.on_error("Source current inválido")
            return

        self._run_async("smu", lambda instrument: self._smu_set_and_message(instrument, "set_source_current", amps, "Source current aplicado", "A"), "Aplicando source current...")

    def smu_set_current_limit(self, payload: dict[str, Any]) -> None:
        try:
            amps = float(payload["current_limit"])
        except (KeyError, TypeError, ValueError):
            self.on_error("Current limit inválido")
            return

        self._run_async("smu", lambda instrument: self._smu_set_and_message(instrument, "set_current_limit", amps, "Current limit aplicado", "A"), "Aplicando current limit...")

    def smu_set_voltage_limit(self, payload: dict[str, Any]) -> None:
        try:
            volts = float(payload["voltage_limit"])
        except (KeyError, TypeError, ValueError):
            self.on_error("Voltage limit inválido")
            return

        self._run_async("smu", lambda instrument: self._smu_set_and_message(instrument, "set_voltage_limit", volts, "Voltage limit aplicado", "V"), "Aplicando voltage limit...")

    def smu_output_on(self) -> None:
        self._run_async("smu", lambda instrument: self._smu_simple_output(instrument, True), "Activando salida SMU...")

    def smu_output_off(self) -> None:
        self._run_async("smu", lambda instrument: self._smu_simple_output(instrument, False), "Desactivando salida SMU...")

    def smu_measure_voltage(self) -> None:
        self._run_async("smu", lambda instrument: f"Tensión medida: {float(instrument.measure_voltage()):.6g} V", "Midiendo tensión SMU...")

    def smu_measure_current(self) -> None:
        self._run_async("smu", lambda instrument: f"Corriente medida: {float(instrument.measure_current()):.6g} A", "Midiendo corriente SMU...")

    # -------- Osciloscopio --------
    def oscilloscope_autoscale(self) -> None:
        self._run_async("oscilloscope", lambda instrument: self._osc_simple_action(instrument, "autoscale", "Autoscale ejecutado"), "Ejecutando autoscale...")

    def oscilloscope_run(self) -> None:
        self._run_async("oscilloscope", lambda instrument: self._osc_simple_action(instrument, "run", "Osciloscopio en RUN"), "Ejecutando RUN...")

    def oscilloscope_stop(self) -> None:
        self._run_async("oscilloscope", lambda instrument: self._osc_simple_action(instrument, "stop", "Osciloscopio en STOP"), "Ejecutando STOP...")

    def oscilloscope_single(self) -> None:
        self._run_async("oscilloscope", lambda instrument: self._osc_simple_action(instrument, "single", "Osciloscopio en SINGLE"), "Ejecutando SINGLE...")

    def oscilloscope_measure_frequency(self, payload: dict[str, Any]) -> None:
        self._run_osc_measure("measure_frequency", "Frecuencia", "Hz", payload)

    def oscilloscope_measure_vpp(self, payload: dict[str, Any]) -> None:
        self._run_osc_measure("measure_vpp", "Vpp", "V", payload)

    def oscilloscope_measure_vrms(self, payload: dict[str, Any]) -> None:
        self._run_osc_measure("measure_vrms", "Vrms", "V", payload)

    def oscilloscope_measure_mean(self, payload: dict[str, Any]) -> None:
        self._run_osc_measure("measure_mean", "Media", "V", payload)

    def oscilloscope_measure_offset(self, payload: dict[str, Any]) -> None:
        self._run_osc_measure("measure_offset", "Offset", "V", payload)

    def _run_osc_measure(self, method_name: str, label: str, unit: str, payload: dict[str, Any]) -> None:
        try:
            channel = int(payload.get("channel", 1))
        except (TypeError, ValueError):
            self.on_error("Canal inválido")
            return

        self._run_async(
            "oscilloscope",
            lambda instrument: f"{label}: {float(getattr(instrument, method_name)(channel)):.6g} {unit} (CH{channel})",
            f"Midiendo {label.lower()}...",
        )

    @staticmethod
    def _osc_simple_action(instrument: Any, method_name: str, message: str) -> str:
        getattr(instrument, method_name)()
        return message

    @staticmethod
    def _smu_set_and_message(instrument: Any, method_name: str, value: float, label: str, unit: str) -> str:
        getattr(instrument, method_name)(value)
        return f"{label}: {value:.6g} {unit}"

    @staticmethod
    def _smu_simple_output(instrument: Any, enable: bool) -> str:
        if enable:
            instrument.output_on()
            return "Salida SMU activada"
        instrument.output_off()
        return "Salida SMU desactivada"

    def _run_multimeter_measure(self, method_name: str, scpi_query: str, label: str) -> None:
        def operation(instrument: Any) -> str:
            if hasattr(instrument, method_name):
                value = float(getattr(instrument, method_name)())
            elif hasattr(instrument, "query"):
                value = float(str(instrument.query(scpi_query)).strip())
            else:
                raise RuntimeError(f"Instrumento no soporta {label.lower()}")
            unit = "V" if "Tensión" in label else "A" if "Corriente" in label else "Ω"
            return f"{label}: {value:.6g} {unit}"

        self._run_async("multimeter", operation, f"Midiendo {label.lower()}...")

    # -------- Generador --------
    FUNCTION_GENERATOR_LIMITS = {
        "frequency": (1e-6, 30e6, "Hz"),
        "amplitude": (0.001, 20.0, "Vpp"),
        "offset": (-10.0, 10.0, "V"),
        "phase": (-360.0, 360.0, "°"),
        "square_duty_cycle": (0.01, 99.99, "%"),
        "ramp_symmetry": (0.0, 100.0, "%"),
        "pulse_width": (16e-9, 2000.0, "s"),
        "pulse_lead_edge": (1e-9, 1.0, "s"),
        "pulse_trail_edge": (1e-9, 1.0, "s"),
    }

    def function_generator_apply_config(self, payload: dict[str, Any]) -> None:
        try:
            channel = int(payload.get("channel", 1))
            output_load = str(payload.get("output_load", "INF")).strip().upper()
            waveform = str(payload["waveform"]).strip().upper()
            frequency = float(payload["frequency"])
            amplitude = float(payload["amplitude"])
            offset = float(payload["offset"])
            phase = float(payload.get("phase", 0.0))
            square_duty_cycle = float(payload.get("square_duty_cycle", 50.0))
            ramp_symmetry = float(payload.get("ramp_symmetry", 100.0))
            pulse_width = float(payload.get("pulse_width", 0.001))
            pulse_lead_edge = float(payload.get("pulse_lead_edge", 1e-9))
            pulse_trail_edge = float(payload.get("pulse_trail_edge", 1e-9))
        except (KeyError, TypeError, ValueError):
            self.on_error("Configuración del generador inválida")
            return

        if channel not in {1, 2}:
            self.on_error("Canal del generador inválido. Usa 1 o 2.")
            return

        normalized_output_load = self._normalize_function_generator_output_load(output_load)
        if normalized_output_load is None:
            self.on_error("Carga del generador inválida. Usa High-Z/INF o 50 Ω.")
            return

        values_to_validate = {
            "frequency": frequency,
            "amplitude": amplitude,
            "offset": offset,
            "phase": phase,
        }
        if waveform in {"SQUARE", "SQU"}:
            values_to_validate["square_duty_cycle"] = square_duty_cycle
        if waveform == "RAMP":
            values_to_validate["ramp_symmetry"] = ramp_symmetry
        if waveform in {"PULSE", "PULS"}:
            values_to_validate.update(
                {
                    "pulse_width": pulse_width,
                    "pulse_lead_edge": pulse_lead_edge,
                    "pulse_trail_edge": pulse_trail_edge,
                }
            )

        validation_error = self._validate_function_generator_limits(values_to_validate)
        if validation_error:
            self.on_error(validation_error)
            return

        output_window_error = self._validate_function_generator_output_window(amplitude, offset)
        if output_window_error:
            self.on_error(output_window_error)
            return

        def operation(instrument: Any) -> str:
            if hasattr(instrument, "set_waveform"):
                if hasattr(instrument, "set_channel"):
                    instrument.set_channel(channel)
                if hasattr(instrument, "set_output_load"):
                    instrument.set_output_load(normalized_output_load)
                instrument.set_waveform(waveform)
                instrument.set_frequency(frequency)
                instrument.set_amplitude(amplitude)
                instrument.set_offset(offset)
                if hasattr(instrument, "set_phase"):
                    instrument.set_phase(phase)
                if waveform in {"SQUARE", "SQU"} and hasattr(instrument, "set_square_duty_cycle"):
                    instrument.set_square_duty_cycle(square_duty_cycle)
                if waveform == "RAMP" and hasattr(instrument, "set_ramp_symmetry"):
                    instrument.set_ramp_symmetry(ramp_symmetry)
                if waveform in {"PULSE", "PULS"}:
                    if hasattr(instrument, "set_pulse_width"):
                        instrument.set_pulse_width(pulse_width)
                    if hasattr(instrument, "set_pulse_lead_edge"):
                        instrument.set_pulse_lead_edge(pulse_lead_edge)
                    if hasattr(instrument, "set_pulse_trail_edge"):
                        instrument.set_pulse_trail_edge(pulse_trail_edge)
            elif hasattr(instrument, "write"):
                instrument.write(f"OUTP{channel}:LOAD {normalized_output_load}")
                instrument.write(f"SOUR{channel}:FUNC {waveform}")
                instrument.write(f"SOUR{channel}:FREQ {frequency}")
                instrument.write(f"SOUR{channel}:VOLT {amplitude}")
                instrument.write(f"SOUR{channel}:VOLT:OFFS {offset}")
                instrument.write(f"SOUR{channel}:PHAS {phase}")
                if waveform in {"SQUARE", "SQU"}:
                    instrument.write(f"SOUR{channel}:FUNC:SQU:DCYC {square_duty_cycle}")
                if waveform == "RAMP":
                    instrument.write(f"SOUR{channel}:FUNC:RAMP:SYMM {ramp_symmetry}")
                if waveform in {"PULSE", "PULS"}:
                    instrument.write(f"SOUR{channel}:FUNC:PULS:WIDT {pulse_width}")
                    instrument.write(f"SOUR{channel}:FUNC:PULS:TRAN:LEAD {pulse_lead_edge}")
                    instrument.write(f"SOUR{channel}:FUNC:PULS:TRAN:TRA {pulse_trail_edge}")
            else:
                raise RuntimeError("Instrumento no soporta configurar generador")
            details = [
                f"CH{channel}",
                f"load={normalized_output_load}",
                f"waveform={waveform}",
                f"f={frequency} Hz",
                f"A={amplitude} V",
                f"offset={offset} V",
                f"phase={phase} °",
            ]
            if waveform in {"SQUARE", "SQU"}:
                details.append(f"duty={square_duty_cycle} %")
            if waveform == "RAMP":
                details.append(f"symmetry={ramp_symmetry} %")
            if waveform in {"PULSE", "PULS"}:
                details.extend(
                    [
                        f"width={pulse_width} s",
                        f"lead={pulse_lead_edge} s",
                        f"trail={pulse_trail_edge} s",
                    ]
                )
            return "Configuración aplicada: " + ", ".join(details)

        self._run_async("function_generator", operation, "Aplicando configuración del generador...")

    @classmethod
    def _validate_function_generator_limits(cls, values: dict[str, float]) -> str | None:
        labels = {
            "frequency": "Frecuencia",
            "amplitude": "Amplitud",
            "offset": "Offset",
            "phase": "Fase",
            "square_duty_cycle": "Duty cycle",
            "ramp_symmetry": "Simetría de rampa",
            "pulse_width": "Pulse width",
            "pulse_lead_edge": "Pulse lead edge",
            "pulse_trail_edge": "Pulse trail edge",
        }
        for key, value in values.items():
            min_value, max_value, unit = cls.FUNCTION_GENERATOR_LIMITS[key]
            if not min_value <= value <= max_value:
                return (
                    f"{labels[key]} fuera de rango: {value:g} {unit}. "
                    f"Rango permitido: {min_value:g} a {max_value:g} {unit}."
                )
        return None

    @staticmethod
    def _validate_function_generator_output_window(amplitude_vpp: float, offset_v: float) -> str | None:
        max_peak = 10.0
        required_peak = abs(offset_v) + amplitude_vpp / 2.0
        if required_peak > max_peak:
            max_amplitude = max(0.0, 2.0 * (max_peak - abs(offset_v)))
            return (
                "Combinación amplitud/offset fuera de rango: "
                f"|offset| + Vpp/2 = {required_peak:g} V, máximo {max_peak:g} V en abierto. "
                f"Con offset={offset_v:g} V, la amplitud máxima es {max_amplitude:g} Vpp."
            )
        return None

    @staticmethod
    def _normalize_function_generator_output_load(load: str) -> str | None:
        text = str(load).strip().upper().replace("Ω", "OHM").replace(" ", "")
        if text in {"INF", "INFINITY", "HIGHZ", "HIGH-Z", "HIGH-Z/INF", "HIGHZ/INF", "HIZ", "HZ", "1MOHM", "1M", "1MEG"}:
            return "INF"
        if text in {"50", "50.0", "50OHM", "50OHMS"}:
            return "50"
        return None

    def function_generator_output_on(self, payload: dict[str, Any] | None = None) -> None:
        try:
            channel = int((payload or {}).get("channel", 1) or 1)
        except (TypeError, ValueError):
            self.on_error("Canal del generador inválido. Usa 1 o 2.")
            return
        if channel not in {1, 2}:
            self.on_error("Canal del generador inválido. Usa 1 o 2.")
            return
        output_load = (payload or {}).get("output_load")
        normalized_output_load = None
        if output_load not in {None, ""}:
            normalized_output_load = self._normalize_function_generator_output_load(str(output_load))
            if normalized_output_load is None:
                self.on_error("Carga del generador inválida. Usa High-Z/INF o 50 Ω.")
                return

        def operation(instrument: Any) -> str:
            if hasattr(instrument, "set_channel"):
                instrument.set_channel(channel)
            if normalized_output_load is not None:
                if hasattr(instrument, "set_output_load"):
                    instrument.set_output_load(normalized_output_load)
                elif hasattr(instrument, "write"):
                    instrument.write(f"OUTP{channel}:LOAD {normalized_output_load}")
            if hasattr(instrument, "output_on"):
                instrument.output_on()
            elif hasattr(instrument, "write"):
                instrument.write(f"OUTP{channel} ON")
            else:
                raise RuntimeError("Instrumento no soporta salida ON")
            return f"Salida del generador CH{channel} activada"

        self._run_async("function_generator", operation, "Activando salida del generador...")

    def function_generator_output_off(self, payload: dict[str, Any] | None = None) -> None:
        try:
            channel = int((payload or {}).get("channel", 1) or 1)
        except (TypeError, ValueError):
            self.on_error("Canal del generador inválido. Usa 1 o 2.")
            return
        if channel not in {1, 2}:
            self.on_error("Canal del generador inválido. Usa 1 o 2.")
            return

        def operation(instrument: Any) -> str:
            if hasattr(instrument, "set_channel"):
                instrument.set_channel(channel)
            if hasattr(instrument, "output_off"):
                instrument.output_off()
            elif hasattr(instrument, "write"):
                instrument.write(f"OUTP{channel} OFF")
            else:
                raise RuntimeError("Instrumento no soporta salida OFF")
            return f"Salida del generador CH{channel} desactivada"

        self._run_async("function_generator", operation, "Desactivando salida del generador...")

    # -------- Infra común --------
    def _run_async(self, expected_type: str, operation: Callable[[Any], str], running_message: str) -> None:
        context = self.get_context()
        session = context.get("session")
        concrete_instrument = context.get("instrument")
        current_type = str(context.get("instrument_type", "unknown"))
        resource_name = str(context.get("resource_name", "unknown"))

        if session is None:
            self.on_error("No hay instrumento conectado")
            return
        if current_type != expected_type:
            self.on_error(f"Operación no válida para tipo actual: {current_type}")
            return

        def worker() -> None:
            self.post_to_ui(lambda: self.on_busy_changed(True))
            self.post_to_ui(lambda: self.on_status(running_message))
            try:
                instrument = self._resolve_instrument(
                    resource_name=resource_name,
                    instrument_type=current_type,
                    session=session,
                    concrete_instrument=concrete_instrument,
                )
                result_message = operation(instrument)
                self.logger.info(result_message)
                self.post_to_ui(lambda: self.on_result(result_message))
            except Exception as exc:
                self.logger.exception("Error en operación manual")
                self.post_to_ui(lambda: self.on_error(f"Error en control manual: {exc}"))
            finally:
                self.post_to_ui(lambda: self.on_busy_changed(False))

        threading.Thread(target=worker, daemon=True).start()

    def _resolve_instrument(
        self,
        resource_name: str,
        instrument_type: str,
        session: Any,
        concrete_instrument: Any | None = None,
    ) -> Any:
        key = f"{instrument_type}:{resource_name}"

        if concrete_instrument is not None:
            return concrete_instrument

        if instrument_type == "power_supply":
            required = ("set_voltage", "output_on", "output_off", "measure_voltage", "measure_current")
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._cache:
                self.logger.info("Control manual usando mock de fuente para %s", resource_name)
                self._cache[key] = _MockPowerSupplyManual()
            return self._cache[key]

        if instrument_type == "smu":
            required = (
                "set_source_voltage",
                "set_source_current",
                "set_current_limit",
                "set_voltage_limit",
                "output_on",
                "output_off",
                "measure_voltage",
                "measure_current",
            )
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._cache:
                self.logger.info("Control manual usando mock de SMU para %s", resource_name)
                self._cache[key] = _MockSmuManual()
            return self._cache[key]

        if instrument_type == "oscilloscope":
            required = (
                "autoscale",
                "run",
                "stop",
                "single",
                "measure_frequency",
                "measure_vpp",
                "measure_vrms",
                "measure_mean",
                "measure_offset",
            )
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._cache:
                self.logger.info("Control manual usando mock de osciloscopio para %s", resource_name)
                self._cache[key] = _MockOscilloscopeManual()
            return self._cache[key]

        if instrument_type == "multimeter":
            required = ("measure_voltage_dc", "measure_current_dc", "measure_resistance")
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._cache:
                self.logger.info("Control manual usando mock de multímetro para %s", resource_name)
                self._cache[key] = _MockMultimeterManual()
            return self._cache[key]

        required = ("set_waveform", "set_frequency", "set_amplitude", "set_offset", "output_on", "output_off")
        if all(hasattr(session, attr) for attr in required):
            return session
        if key not in self._cache:
            self.logger.info("Control manual usando mock de generador para %s", resource_name)
            self._cache[key] = _MockFunctionGeneratorManual()
        return self._cache[key]
