"""Vista de control manual dual para dos instrumentos VISA."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable


class DualManualView(ttk.Frame):
    """Pantalla con dos bloques simétricos de control manual.

    No incluye automatización: cada bloque opera manualmente sobre su propio
    contexto de instrumento.
    """

    def __init__(self, parent: tk.Widget, on_action: Callable[[str, str, dict[str, object] | None], None]):
        super().__init__(parent, padding=(6, 6, 6, 2))
        self.on_action = on_action
        self._action_buttons: dict[str, list[ttk.Button]] = {"A": [], "B": []}
        self._status_vars: dict[str, tk.StringVar] = {}
        self._block_frames: dict[str, ttk.Frame] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Control manual dual", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))
        ttk.Label(
            self,
            text="Control manual independiente de dos instrumentos conectados. La automatización sigue en la vista de instrumento único.",
            foreground="#56616d",
        ).pack(anchor="w", pady=(0, 8))
        ttk.Separator(self, orient="horizontal").pack(fill="x", pady=(0, 10))

        self.content = ttk.Frame(self)
        self.content.pack(fill="both", expand=True)
        self.content.grid_columnconfigure((0, 1), weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        for index, slot in enumerate(("A", "B")):
            block = ttk.LabelFrame(self.content, text=f"Instrumento {slot}", style="Section.TLabelframe", padding=12)
            block.grid(row=0, column=index, sticky="nsew", padx=(0, 6) if slot == "A" else (6, 0))
            block.grid_columnconfigure(0, weight=1)
            self._block_frames[slot] = block
            self._status_vars[slot] = tk.StringVar(value="Sin instrumento")

    def set_slot(self, slot: str, resource_name: str, idn: str, instrument_type: str) -> None:
        parent = self._block_frames[slot]
        for child in parent.winfo_children():
            child.destroy()
        self._action_buttons[slot] = []

        info = ttk.Frame(parent)
        info.pack(fill="x", pady=(0, 10))
        info.grid_columnconfigure(1, weight=1)
        details = [
            ("Recurso", resource_name or "-"),
            ("IDN", idn or "-"),
            ("Tipo", instrument_type or "unknown"),
        ]
        for row, (label, value) in enumerate(details):
            ttk.Label(info, text=f"{label}:", font=("Segoe UI", 9, "bold")).grid(row=row, column=0, sticky="nw", pady=2)
            ttk.Label(info, text=value, wraplength=390, justify="left").grid(row=row, column=1, sticky="nw", padx=(8, 0), pady=2)

        status = ttk.LabelFrame(parent, text="Estado", style="Section.TLabelframe", padding=8)
        status.pack(fill="x", pady=(0, 10))
        self._status_vars[slot].set("Instrumento listo")
        ttk.Label(status, textvariable=self._status_vars[slot], wraplength=420, justify="left").pack(anchor="w")

        manual = ttk.LabelFrame(parent, text="Control manual", style="Section.TLabelframe", padding=10)
        manual.pack(fill="both", expand=True)
        if instrument_type == "power_supply":
            self._build_power_supply(slot, manual)
        elif instrument_type == "smu":
            self._build_smu(slot, manual)
        elif instrument_type == "oscilloscope":
            self._build_oscilloscope(slot, manual)
        elif instrument_type == "multimeter":
            self._build_multimeter(slot, manual)
        elif instrument_type == "function_generator":
            self._build_function_generator(slot, manual)
        else:
            ttk.Label(manual, text="No hay control manual disponible para este tipo.").pack(anchor="w")

    def set_slot_status(self, slot: str, message: str) -> None:
        if slot in self._status_vars:
            self._status_vars[slot].set(message)

    def set_slot_busy(self, slot: str, is_busy: bool) -> None:
        state = "disabled" if is_busy else "normal"
        for button in self._action_buttons.get(slot, []):
            button.configure(state=state)

    def _register(self, slot: str, *buttons: ttk.Button) -> None:
        self._action_buttons.setdefault(slot, []).extend(buttons)

    def _emit(self, slot: str, action: str, payload: dict[str, object] | None = None) -> None:
        self.on_action(slot, action, payload)

    @staticmethod
    def _add_labeled_entry(parent: ttk.Frame, row: int, label: str, var: tk.StringVar) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Entry(parent, textvariable=var).grid(row=row, column=1, sticky="ew", pady=4)

    def _build_power_supply(self, slot: str, parent: ttk.LabelFrame) -> None:
        voltage_var = tk.StringVar(value="5.0")
        current_var = tk.StringVar(value="1.0")
        self._add_labeled_entry(parent, 0, "Voltaje (V)", voltage_var)
        btn_v = ttk.Button(parent, text="Aplicar voltaje", command=lambda: self._emit(slot, "apply_power_supply_voltage", {"voltage": voltage_var.get()}))
        btn_v.grid(row=0, column=2, padx=(8, 0), sticky="ew")
        self._add_labeled_entry(parent, 1, "Límite corriente (A)", current_var)
        btn_i = ttk.Button(parent, text="Aplicar límite", command=lambda: self._emit(slot, "apply_power_supply_current_limit", {"current_limit": current_var.get()}))
        btn_i.grid(row=1, column=2, padx=(8, 0), sticky="ew")
        row = ttk.Frame(parent)
        row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        row.grid_columnconfigure((0, 1, 2, 3), weight=1)
        btn_on = ttk.Button(row, text="Salida ON", command=lambda: self._emit(slot, "power_supply_output_on"))
        btn_off = ttk.Button(row, text="Salida OFF", command=lambda: self._emit(slot, "power_supply_output_off"))
        btn_mv = ttk.Button(row, text="Leer tensión", command=lambda: self._emit(slot, "power_supply_measure_voltage"))
        btn_mi = ttk.Button(row, text="Leer corriente", command=lambda: self._emit(slot, "power_supply_measure_current"))
        for col, btn in enumerate((btn_on, btn_off, btn_mv, btn_mi)):
            btn.grid(row=0, column=col, padx=3, sticky="ew")
        parent.grid_columnconfigure(1, weight=1)
        self._register(slot, btn_v, btn_i, btn_on, btn_off, btn_mv, btn_mi)

    def _build_multimeter(self, slot: str, parent: ttk.LabelFrame) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1, 2), weight=1)
        buttons = [
            ttk.Button(row, text="Medir tensión DC", command=lambda: self._emit(slot, "multimeter_measure_voltage_dc")),
            ttk.Button(row, text="Medir corriente DC", command=lambda: self._emit(slot, "multimeter_measure_current_dc")),
            ttk.Button(row, text="Medir resistencia", command=lambda: self._emit(slot, "multimeter_measure_resistance")),
        ]
        for col, btn in enumerate(buttons):
            btn.grid(row=0, column=col, padx=3, sticky="ew")
        self._register(slot, *buttons)

    def _build_smu(self, slot: str, parent: ttk.LabelFrame) -> None:
        source_v_var = tk.StringVar(value="1.0")
        source_i_var = tk.StringVar(value="0.001")
        current_limit_var = tk.StringVar(value="0.01")
        voltage_limit_var = tk.StringVar(value="10.0")
        rows = [
            ("Source voltage (V)", source_v_var, "smu_set_source_voltage", "voltage", "Aplicar V source"),
            ("Source current (A)", source_i_var, "smu_set_source_current", "current", "Aplicar I source"),
            ("Current limit (A)", current_limit_var, "smu_set_current_limit", "current_limit", "Aplicar I limit"),
            ("Voltage limit (V)", voltage_limit_var, "smu_set_voltage_limit", "voltage_limit", "Aplicar V limit"),
        ]
        buttons: list[ttk.Button] = []
        for row_idx, (label, var, action, key, text) in enumerate(rows):
            self._add_labeled_entry(parent, row_idx, label, var)
            btn = ttk.Button(parent, text=text, command=lambda a=action, k=key, v=var: self._emit(slot, a, {k: v.get()}))
            btn.grid(row=row_idx, column=2, padx=(8, 0), sticky="ew")
            buttons.append(btn)
        row = ttk.Frame(parent)
        row.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        row.grid_columnconfigure((0, 1, 2, 3), weight=1)
        extra = [
            ttk.Button(row, text="Output ON", command=lambda: self._emit(slot, "smu_output_on")),
            ttk.Button(row, text="Output OFF", command=lambda: self._emit(slot, "smu_output_off")),
            ttk.Button(row, text="Medir tensión", command=lambda: self._emit(slot, "smu_measure_voltage")),
            ttk.Button(row, text="Medir corriente", command=lambda: self._emit(slot, "smu_measure_current")),
        ]
        for col, btn in enumerate(extra):
            btn.grid(row=0, column=col, padx=3, sticky="ew")
        parent.grid_columnconfigure(1, weight=1)
        self._register(slot, *buttons, *extra)

    def _build_oscilloscope(self, slot: str, parent: ttk.LabelFrame) -> None:
        channel_var = tk.StringVar(value="1")
        ttk.Label(parent, text="Canal").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Combobox(parent, textvariable=channel_var, state="readonly", values=["1", "2", "3", "4"]).grid(row=0, column=1, sticky="ew", pady=4)
        top = ttk.Frame(parent)
        top.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 4))
        top.grid_columnconfigure((0, 1, 2, 3), weight=1)
        buttons = [
            ttk.Button(top, text="Autoscale", command=lambda: self._emit(slot, "oscilloscope_autoscale")),
            ttk.Button(top, text="Run", command=lambda: self._emit(slot, "oscilloscope_run")),
            ttk.Button(top, text="Stop", command=lambda: self._emit(slot, "oscilloscope_stop")),
            ttk.Button(top, text="Single", command=lambda: self._emit(slot, "oscilloscope_single")),
        ]
        for col, btn in enumerate(buttons):
            btn.grid(row=0, column=col, padx=3, sticky="ew")
        meas = ttk.Frame(parent)
        meas.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        meas.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        measure_buttons = [
            ttk.Button(meas, text="Medir frecuencia", command=lambda: self._emit(slot, "oscilloscope_measure_frequency", {"channel": channel_var.get()})),
            ttk.Button(meas, text="Medir Vpp", command=lambda: self._emit(slot, "oscilloscope_measure_vpp", {"channel": channel_var.get()})),
            ttk.Button(meas, text="Medir Vrms", command=lambda: self._emit(slot, "oscilloscope_measure_vrms", {"channel": channel_var.get()})),
            ttk.Button(meas, text="Medir offset", command=lambda: self._emit(slot, "oscilloscope_measure_offset", {"channel": channel_var.get()})),
            ttk.Button(meas, text="Medir media", command=lambda: self._emit(slot, "oscilloscope_measure_mean", {"channel": channel_var.get()})),
        ]
        for col, btn in enumerate(measure_buttons):
            btn.grid(row=0, column=col, padx=3, sticky="ew")
        parent.grid_columnconfigure(1, weight=1)
        self._register(slot, *buttons, *measure_buttons)

    def _build_function_generator(self, slot: str, parent: ttk.LabelFrame) -> None:
        channel_var = tk.StringVar(value="1")
        output_load_var = tk.StringVar(value="High-Z / INF")
        waveform_var = tk.StringVar(value="SINE")
        freq_var = tk.StringVar(value="1000")
        amp_var = tk.StringVar(value="1.0")
        offset_var = tk.StringVar(value="0.0")
        phase_var = tk.StringVar(value="0.0")
        duty_var = tk.StringVar(value="50.0")
        ramp_symmetry_var = tk.StringVar(value="100.0")
        pulse_width_var = tk.StringVar(value="0.001")
        pulse_lead_edge_var = tk.StringVar(value="0.000000001")
        pulse_trail_edge_var = tk.StringVar(value="0.000000001")

        def add_compact_entry(row: int, col: int, label: str, var: tk.StringVar, container: ttk.Frame = parent) -> None:
            ttk.Label(container, text=label).grid(row=row, column=col * 2, sticky="w", padx=(0, 6), pady=3)
            ttk.Entry(container, textvariable=var, width=10).grid(row=row, column=col * 2 + 1, sticky="ew", padx=(0, 8), pady=3)

        ttk.Label(parent, text="Canal").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Combobox(parent, textvariable=channel_var, state="readonly", values=["1", "2"], width=8).grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=3)
        ttk.Label(parent, text="Forma de onda").grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)
        waveform_combo = ttk.Combobox(parent, textvariable=waveform_var, state="readonly", values=["SINE", "SQUARE", "TRIANGLE", "RAMP", "PULSE"])
        waveform_combo.grid(row=0, column=3, sticky="ew", padx=(0, 8), pady=3)
        ttk.Label(parent, text="Carga salida").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Combobox(parent, textvariable=output_load_var, state="readonly", values=["High-Z / INF", "50 Ω"], width=12).grid(
            row=1, column=1, sticky="ew", padx=(0, 8), pady=3
        )
        add_compact_entry(2, 0, "Frecuencia (Hz)", freq_var)
        add_compact_entry(2, 1, "Amplitud (Vpp)", amp_var)
        add_compact_entry(3, 0, "Offset (V)", offset_var)
        add_compact_entry(3, 1, "Fase (°)", phase_var)

        wave_specific_frame = ttk.Frame(parent)
        wave_specific_frame.grid(row=4, column=0, columnspan=4, sticky="ew")
        wave_specific_frame.grid_columnconfigure((1, 3), weight=1)

        def refresh_wave_specific_fields(_event: tk.Event | None = None) -> None:
            for child in wave_specific_frame.winfo_children():
                child.destroy()
            waveform = waveform_var.get().upper()
            if waveform == "SQUARE":
                add_compact_entry(0, 0, "Duty cycle (%)", duty_var, wave_specific_frame)
            elif waveform == "RAMP":
                add_compact_entry(0, 0, "Simetría (%)", ramp_symmetry_var, wave_specific_frame)
            elif waveform == "PULSE":
                add_compact_entry(0, 0, "Pulse width (s)", pulse_width_var, wave_specific_frame)
                add_compact_entry(0, 1, "Lead edge (s)", pulse_lead_edge_var, wave_specific_frame)
                add_compact_entry(1, 0, "Trail edge (s)", pulse_trail_edge_var, wave_specific_frame)

        waveform_combo.bind("<<ComboboxSelected>>", refresh_wave_specific_fields)
        refresh_wave_specific_fields()
        btn_apply = ttk.Button(
            parent,
            text="Aplicar configuración",
            command=lambda: self._emit(
                slot,
                "function_generator_apply_config",
                {
                    "channel": channel_var.get(),
                    "output_load": output_load_var.get(),
                    "waveform": waveform_var.get(),
                    "frequency": freq_var.get(),
                    "amplitude": amp_var.get(),
                    "offset": offset_var.get(),
                    "phase": phase_var.get(),
                    "square_duty_cycle": duty_var.get(),
                    "ramp_symmetry": ramp_symmetry_var.get(),
                    "pulse_width": pulse_width_var.get(),
                    "pulse_lead_edge": pulse_lead_edge_var.get(),
                    "pulse_trail_edge": pulse_trail_edge_var.get(),
                },
            ),
        )
        btn_apply.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        row = ttk.Frame(parent)
        row.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        row.grid_columnconfigure((0, 1), weight=1)
        btn_on = ttk.Button(
            row,
            text="Salida ON",
            command=lambda: self._emit(
                slot,
                "function_generator_output_on",
                {"channel": channel_var.get(), "output_load": output_load_var.get()},
            ),
        )
        btn_off = ttk.Button(row, text="Salida OFF", command=lambda: self._emit(slot, "function_generator_output_off", {"channel": channel_var.get()}))
        btn_on.grid(row=0, column=0, padx=3, sticky="ew")
        btn_off.grid(row=0, column=1, padx=3, sticky="ew")
        parent.grid_columnconfigure((1, 3), weight=1)
        self._register(slot, btn_apply, btn_on, btn_off)