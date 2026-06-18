"""Presenter para ejecutar automatizaciones desde la vista de instrumento.

Mantiene desacoplada la lógica de negocio de Tkinter.
"""

from __future__ import annotations

import logging
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from automation.experiment_controller import ExperimentController
from automation.sequences import (
    FrequencySweepConfig,
    OscilloscopeMeasurementConfig,
    PeriodicMeasurementConfig,
    SmuVoltageSweepConfig,
    VoltageSweepConfig,
)


class _MockPowerSupplyAutomation:
    def __init__(self) -> None:
        self._v = 0.0
        self._out = False

    def set_voltage(self, volts: float) -> None:
        self._v = float(volts)

    def output_on(self) -> None:
        self._out = True

    def output_off(self) -> None:
        self._out = False

    def measure_voltage(self) -> float:
        return self._v

    def measure_current(self) -> float:
        return self._v / 10.0


class _MockMultimeterAutomation:
    def __init__(self) -> None:
        self._v = 1.0
        self._i = 0.1
        self._r = 100.0

    def measure_voltage_dc(self) -> float:
        self._v += 0.2
        return self._v

    def measure_current_dc(self) -> float:
        self._i += 0.02
        return self._i

    def measure_resistance(self) -> float:
        self._r += 2.0
        return self._r


class _MockFunctionGeneratorAutomation:
    def __init__(self) -> None:
        self._channel = 1
        self._waveform = "SINE"
        self._frequency = 1_000.0
        self._amplitude = 1.0
        self._offset = 0.0
        self._out = False

    def set_channel(self, channel: int) -> None:
        self._channel = int(channel)

    def set_waveform(self, waveform: str) -> None:
        self._waveform = waveform

    def set_frequency(self, hz: float) -> None:
        self._frequency = float(hz)

    def set_amplitude(self, volts: float) -> None:
        self._amplitude = float(volts)

    def set_offset(self, volts: float) -> None:
        self._offset = float(volts)

    def output_on(self) -> None:
        self._out = True

    def output_off(self) -> None:
        self._out = False


class _MockSmuAutomation:
    def __init__(self) -> None:
        self._source_voltage = 0.0
        self._current_limit = 0.01
        self._out = False

    def set_source_voltage(self, volts: float) -> None:
        self._source_voltage = float(volts)

    def set_current_limit(self, amps: float) -> None:
        self._current_limit = float(amps)

    def output_on(self) -> None:
        self._out = True

    def output_off(self) -> None:
        self._out = False

    def measure_voltage(self) -> float:
        return self._source_voltage if self._out else 0.0

    def measure_current(self) -> float:
        if not self._out:
            return 0.0
        return min(self._current_limit, abs(self._source_voltage) / 1000.0)


class _MockOscilloscopeAutomation:
    def measure_frequency(self, channel: int = 1) -> float:
        return 1000.0 * channel

    def measure_vpp(self, channel: int = 1) -> float:
        return 2.0 * channel

    def measure_vrms(self, channel: int = 1) -> float:
        return 0.707 * channel

    def measure_mean(self, channel: int = 1) -> float:
        return 0.1 * channel

    def measure_offset(self, channel: int = 1) -> float:
        return 0.1 * channel



class InstrumentAutomationPresenter:

    _DEFAULT_CSV_NAMES = {
        "power_supply": "barrido_fuente",
        "multimeter": "adquisicion_multimetro",
        "smu": "barrido_smu",
        "oscilloscope": "adquisicion_osciloscopio",
        "function_generator": "barrido_generador_funciones",
    }

    def ask_csv_filename_and_folder(self, default_name: str, default_folder: str) -> tuple[str, str] | None:
        import tkinter as tk
        from tkinter import filedialog
        root = tk._default_root
        dialog = tk.Toplevel(root)
        dialog.title("Guardar CSV del experimento")
        dialog.geometry("440x170")
        dialog.resizable(False, False)
        dialog.grab_set()

        name_var = tk.StringVar(value=default_name)
        folder_var = tk.StringVar(value=default_folder)

        tk.Label(dialog, text="Nombre del archivo (sin .csv):").pack(pady=(10, 0))
        name_entry = tk.Entry(dialog, textvariable=name_var, width=40)
        name_entry.pack(pady=(0, 10))
        name_entry.focus_set()

        tk.Label(dialog, text="Carpeta de destino:").pack()
        folder_frame = tk.Frame(dialog)
        folder_frame.pack()
        folder_entry = tk.Entry(folder_frame, textvariable=folder_var, width=30)
        folder_entry.pack(side="left")
        def choose_folder():
            folder = filedialog.askdirectory(initialdir=folder_var.get())
            if folder:
                folder_var.set(folder)
        tk.Button(folder_frame, text="Cambiar...", command=choose_folder).pack(side="left", padx=4)

        result = {}
        def on_ok():
            name = name_var.get().strip()
            folder = folder_var.get().strip()
            if not name or not folder:
                return
            result["name"] = name
            result["folder"] = folder
            dialog.destroy()
        def on_cancel():
            dialog.destroy()
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Aceptar", command=on_ok).pack(side="left", padx=8)
        tk.Button(btn_frame, text="Cancelar", command=on_cancel).pack(side="left", padx=8)
        dialog.bind("<Return>", lambda _event: on_ok())
        dialog.bind("<Escape>", lambda _event: on_cancel())

        dialog.wait_window()

        if "name" in result and result["name"] and result["folder"]:
            return result["name"], result["folder"]
        return None

    def _get_default_export_folder(self) -> str:
        default_folder = None
        if self.config_manager is not None:
            settings = self.config_manager.load() if hasattr(self.config_manager, "load") else {}
            default_folder = settings.get("export_dir") or settings.get("output_dir")
        return str(default_folder or "data/exports")

    def _ask_csv_path(self, instrument_type: str) -> str | None:
        default_name = self._DEFAULT_CSV_NAMES.get(instrument_type, "experimento")
        result = self.ask_csv_filename_and_folder(default_name, self._get_default_export_folder())
        if not result:
            return None

        name, folder = result
        filename = name if name.lower().endswith(".csv") else f"{name}.csv"
        return str(Path(folder).expanduser() / filename)

    def __init__(
        self,
        logger: logging.Logger,
        controller: ExperimentController,
        get_context: Callable[[], dict[str, Any]],
        post_to_ui: Callable[[Callable[[], None]], None],
        on_status: Callable[[str], None],
        on_result: Callable[[str], None],
        on_error: Callable[[str], None],
        on_busy_changed: Callable[[bool], None],
        config_manager=None,
    ):
        self.logger = logger
        self.controller = controller
        self.get_context = get_context
        self.post_to_ui = post_to_ui
        self.on_status = on_status
        self.on_result = on_result
        self.on_error = on_error
        self.on_busy_changed = on_busy_changed
        self._instrument_cache: dict[str, Any] = {}
        self.config_manager = config_manager

    def run_power_supply_sweep(self, payload: dict[str, Any]) -> None:
        try:
            config = VoltageSweepConfig(
                start_voltage=float(payload["start_voltage"]),
                end_voltage=float(payload["end_voltage"]),
                step_voltage=float(payload["step_voltage"]),
                wait_s=float(payload.get("wait_s", 0.0)),
                enable_output_on_start=bool(payload.get("enable_output_on_start", True)),
                disable_output_on_finish=bool(payload.get("disable_output_on_finish", True)),
            )
        except (KeyError, TypeError, ValueError) as exc:
            self.on_error(f"Parámetros inválidos para barrido de tensión: {exc}")
            return

        csv_filename = self._ask_csv_path("power_supply")
        if not csv_filename:
            self.on_error("Barrido cancelado por el usuario.")
            return
        self._run_async("Barrido de tensión", "power_supply", config, csv_filename=csv_filename)

    def run_multimeter_acquisition(self, payload: dict[str, Any]) -> None:
        mode = str(payload.get("mode", "")).strip()
        if mode not in {"voltage_dc", "current_dc", "resistance"}:
            self.on_error("Modo de medida inválido. Usa: voltage_dc, current_dc o resistance")
            return

        try:
            config = PeriodicMeasurementConfig(
                mode=mode,
                interval_s=float(payload["interval_s"]),
                num_samples=int(payload["num_samples"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            self.on_error(f"Parámetros inválidos para adquisición periódica: {exc}")
            return

        csv_filename = self._ask_csv_path("multimeter")
        if not csv_filename:
            self.on_error("Adquisición cancelada por el usuario.")
            return

        self._run_async("Adquisición periódica", "multimeter", config, csv_filename=csv_filename)

    def run_smu_voltage_sweep(self, payload: dict[str, Any]) -> None:
        try:
            config = SmuVoltageSweepConfig(
                start_voltage=float(payload["start_voltage"]),
                end_voltage=float(payload["end_voltage"]),
                step_voltage=float(payload["step_voltage"]),
                current_limit=float(payload["current_limit"]),
                wait_s=float(payload.get("wait_s", 0.0)),
                enable_output_on_start=bool(payload.get("enable_output_on_start", True)),
                disable_output_on_finish=bool(payload.get("disable_output_on_finish", True)),
            )
        except (KeyError, TypeError, ValueError) as exc:
            self.on_error(f"Parámetros inválidos para barrido SMU: {exc}")
            return

        csv_filename = self._ask_csv_path("smu")
        if not csv_filename:
            self.on_error("Barrido SMU cancelado por el usuario.")
            return

        self._run_async("Barrido SMU", "smu", config, csv_filename=csv_filename)

    def run_oscilloscope_measurement(self, payload: dict[str, Any]) -> None:
        try:
            acquisition_mode = str(payload.get("acquisition_mode", "manual")).strip().lower()
            config = OscilloscopeMeasurementConfig(
                channel=int(payload["channel"]),
                num_samples=int(payload["num_samples"]),
                acquisition_mode=acquisition_mode,
                interval_s=float(payload["interval_s"]) if acquisition_mode == "manual" else None,
            )
        except (KeyError, TypeError, ValueError) as exc:
            self.on_error(f"Parámetros inválidos para adquisición de osciloscopio: {exc}")
            return

        csv_filename = self._ask_csv_path("oscilloscope")
        if not csv_filename:
            self.on_error("Adquisición de osciloscopio cancelada por el usuario.")
            return

        self._run_async("Adquisición osciloscopio", "oscilloscope", config, csv_filename=csv_filename)

    def run_function_generator_sweep(self, payload: dict[str, Any]) -> None:
        try:
            config = FrequencySweepConfig(
                channel=int(payload.get("channel", 1)),
                waveform=str(payload["waveform"]).strip(),
                start_frequency=float(payload["start_frequency"]),
                end_frequency=float(payload["end_frequency"]),
                step_frequency=float(payload["step_frequency"]),
                amplitude=float(payload["amplitude"]),
                offset=float(payload["offset"]),
                wait_s=float(payload.get("wait_s", 0.0)),
                enable_output_on_start=bool(payload.get("enable_output_on_start", True)),
                disable_output_on_finish=bool(payload.get("disable_output_on_finish", True)),
            )
        except (KeyError, TypeError, ValueError) as exc:
            self.on_error(f"Parámetros inválidos para barrido de frecuencia: {exc}")
            return

        csv_filename = self._ask_csv_path("function_generator")
        if not csv_filename:
            self.on_error("Barrido de frecuencia cancelado por el usuario.")
            return

        self._run_async("Barrido de frecuencia", "function_generator", config, csv_filename=csv_filename)

    def _run_async(self, sequence_label: str, expected_type: str, config: Any, csv_filename: str | None = None) -> None:
        context = self.get_context()
        if context.get("session") is None:
            self.on_error("No hay instrumento conectado")
            return

        instrument_type = str(context.get("instrument_type", "unknown"))
        concrete_instrument = context.get("instrument")
        if instrument_type != expected_type:
            self.on_error(f"Automatización no compatible con tipo actual: {instrument_type}")
            return

        resource_name = str(context.get("resource_name", "unknown"))

        def worker() -> None:
            instrument = None
            self.post_to_ui(lambda: self.on_busy_changed(True))
            self.post_to_ui(lambda: self.on_status(f"Ejecutando: {sequence_label}..."))
            try:
                instrument = self._get_automation_instrument(
                    resource_name,
                    instrument_type,
                    context.get("session"),
                    concrete_instrument,
                )
                resolved_csv_filename = csv_filename or self._build_csv_filename(prefix=expected_type, resource_name=resource_name)

                if expected_type == "power_supply":
                    rows = self.controller.run_power_supply_voltage_sweep(instrument=instrument, config=config, csv_filename=resolved_csv_filename)
                elif expected_type == "smu":
                    rows = self.controller.run_smu_voltage_sweep(instrument=instrument, config=config, csv_filename=resolved_csv_filename)
                elif expected_type == "oscilloscope":
                    rows = self.controller.run_oscilloscope_measurement(instrument=instrument, config=config, csv_filename=resolved_csv_filename)
                elif expected_type == "multimeter":
                    rows = self.controller.run_multimeter_periodic_measurement(
                        instrument=instrument,
                        config=config,
                        csv_filename=resolved_csv_filename,
                    )
                else:
                    rows = self.controller.run_function_generator_frequency_sweep(
                        instrument=instrument,
                        config=config,
                        csv_filename=resolved_csv_filename,
                    )

                csv_path = self.controller.runner.last_output_path or Path(resolved_csv_filename)
                self.logger.info("Automatización '%s' finalizada. Filas=%d | CSV=%s", sequence_label, len(rows), csv_path)
                self.post_to_ui(
                    lambda: self.on_result(
                        f"{sequence_label} finalizada ({len(rows)} filas). CSV: {csv_path}"
                    )
                )
            except Exception as exc:
                self.logger.exception("Error ejecutando automatización '%s'", sequence_label)
                self.post_to_ui(lambda: self.on_error(f"Error en {sequence_label}: {exc}"))
            finally:
                # Reiniciar la sesión del instrumento tras el barrido de fuente solo si se obtuvo instrumento real.
                if expected_type == "power_supply" and instrument is not None:
                    try:
                        # Si hay método close, llamarlo
                        if hasattr(instrument, "close"):
                            instrument.close()
                        # Si hay método open_resource en session, reabrir
                        session = context.get("session")
                        if session and hasattr(session, "resource_manager") and hasattr(session.resource_manager, "open_resource"):
                            new_instrument = session.resource_manager.open_resource(resource_name)
                            context["instrument"] = new_instrument
                    except Exception as exc:
                        self.logger.warning("No se pudo reiniciar la sesión del instrumento tras barrido: %s", exc)
                self.post_to_ui(lambda: self.on_busy_changed(False))

        threading.Thread(target=worker, daemon=True).start()

    def _get_automation_instrument(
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
            required = ("set_voltage", "output_on", "output_off")
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._instrument_cache:
                self.logger.info("Usando mock de fuente para automatización de %s", resource_name)
                self._instrument_cache[key] = _MockPowerSupplyAutomation()
            return self._instrument_cache[key]

        if instrument_type == "smu":
            required = ("set_source_voltage", "set_current_limit", "output_on", "output_off", "measure_voltage", "measure_current")
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._instrument_cache:
                self.logger.info("Usando mock de SMU para automatización de %s", resource_name)
                self._instrument_cache[key] = _MockSmuAutomation()
            return self._instrument_cache[key]

        if instrument_type == "oscilloscope":
            required = ("measure_frequency", "measure_vpp", "measure_vrms", "measure_mean", "measure_offset")
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._instrument_cache:
                self.logger.info("Usando mock de osciloscopio para automatización de %s", resource_name)
                self._instrument_cache[key] = _MockOscilloscopeAutomation()
            return self._instrument_cache[key]

        if instrument_type == "multimeter":
            required = ("measure_voltage_dc", "measure_current_dc", "measure_resistance")
            if all(hasattr(session, attr) for attr in required):
                return session
            if key not in self._instrument_cache:
                self.logger.info("Usando mock de multímetro para automatización de %s", resource_name)
                self._instrument_cache[key] = _MockMultimeterAutomation()
            return self._instrument_cache[key]

        required = ("set_waveform", "set_frequency", "set_amplitude", "set_offset", "output_on", "output_off")
        if all(hasattr(session, attr) for attr in required):
            return session
        if key not in self._instrument_cache:
            self.logger.info("Usando mock de generador para automatización de %s", resource_name)
            self._instrument_cache[key] = _MockFunctionGeneratorAutomation()
        return self._instrument_cache[key]

    @staticmethod
    def _build_csv_filename(prefix: str, resource_name: str) -> str:
        safe_resource = re.sub(r"[^A-Za-z0-9._-]", "_", resource_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{safe_resource}_{timestamp}.csv"
