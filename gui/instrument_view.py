"""Vista Instrumento con control manual y automatización por tipo."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class InstrumentView(ttk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        on_manual_power_supply_set_voltage: callable,
        on_manual_power_supply_set_current: callable,
        on_manual_power_supply_output_on: callable,
        on_manual_power_supply_output_off: callable,
        on_manual_power_supply_measure_voltage: callable,
        on_manual_power_supply_measure_current: callable,
        on_manual_multimeter_measure_voltage: callable,
        on_manual_multimeter_measure_current: callable,
        on_manual_multimeter_measure_resistance: callable,
        on_manual_smu_set_source_voltage: callable,
        on_manual_smu_set_source_current: callable,
        on_manual_smu_set_current_limit: callable,
        on_manual_smu_set_voltage_limit: callable,
        on_manual_smu_output_on: callable,
        on_manual_smu_output_off: callable,
        on_manual_smu_measure_voltage: callable,
        on_manual_smu_measure_current: callable,
        on_manual_oscilloscope_autoscale: callable,
        on_manual_oscilloscope_run: callable,
        on_manual_oscilloscope_stop: callable,
        on_manual_oscilloscope_single: callable,
        on_manual_oscilloscope_measure_frequency: callable,
        on_manual_oscilloscope_measure_vpp: callable,
        on_manual_oscilloscope_measure_vrms: callable,
        on_manual_oscilloscope_measure_mean: callable,
        on_manual_oscilloscope_measure_offset: callable,
        on_manual_function_generator_apply: callable,
        on_manual_function_generator_output_on: callable,
        on_manual_function_generator_output_off: callable,
        on_run_power_supply: callable,
        on_run_smu: callable,
        on_run_multimeter: callable,
        on_run_oscilloscope: callable,
        on_run_function_generator: callable,
    ):
        super().__init__(parent, padding=(6, 6, 6, 2))

        self.on_manual_power_supply_set_voltage = on_manual_power_supply_set_voltage
        self.on_manual_power_supply_set_current = on_manual_power_supply_set_current
        self.on_manual_power_supply_output_on = on_manual_power_supply_output_on
        self.on_manual_power_supply_output_off = on_manual_power_supply_output_off
        self.on_manual_power_supply_measure_voltage = on_manual_power_supply_measure_voltage
        self.on_manual_power_supply_measure_current = on_manual_power_supply_measure_current
        self.on_manual_multimeter_measure_voltage = on_manual_multimeter_measure_voltage
        self.on_manual_multimeter_measure_current = on_manual_multimeter_measure_current
        self.on_manual_multimeter_measure_resistance = on_manual_multimeter_measure_resistance
        self.on_manual_smu_set_source_voltage = on_manual_smu_set_source_voltage
        self.on_manual_smu_set_source_current = on_manual_smu_set_source_current
        self.on_manual_smu_set_current_limit = on_manual_smu_set_current_limit
        self.on_manual_smu_set_voltage_limit = on_manual_smu_set_voltage_limit
        self.on_manual_smu_output_on = on_manual_smu_output_on
        self.on_manual_smu_output_off = on_manual_smu_output_off
        self.on_manual_smu_measure_voltage = on_manual_smu_measure_voltage
        self.on_manual_smu_measure_current = on_manual_smu_measure_current
        self.on_manual_oscilloscope_autoscale = on_manual_oscilloscope_autoscale
        self.on_manual_oscilloscope_run = on_manual_oscilloscope_run
        self.on_manual_oscilloscope_stop = on_manual_oscilloscope_stop
        self.on_manual_oscilloscope_single = on_manual_oscilloscope_single
        self.on_manual_oscilloscope_measure_frequency = on_manual_oscilloscope_measure_frequency
        self.on_manual_oscilloscope_measure_vpp = on_manual_oscilloscope_measure_vpp
        self.on_manual_oscilloscope_measure_vrms = on_manual_oscilloscope_measure_vrms
        self.on_manual_oscilloscope_measure_mean = on_manual_oscilloscope_measure_mean
        self.on_manual_oscilloscope_measure_offset = on_manual_oscilloscope_measure_offset
        self.on_manual_function_generator_apply = on_manual_function_generator_apply
        self.on_manual_function_generator_output_on = on_manual_function_generator_output_on
        self.on_manual_function_generator_output_off = on_manual_function_generator_output_off

        self.on_run_power_supply = on_run_power_supply
        self.on_run_smu = on_run_smu
        self.on_run_multimeter = on_run_multimeter
        self.on_run_oscilloscope = on_run_oscilloscope
        self.on_run_function_generator = on_run_function_generator

        self.resource_var = tk.StringVar(value="-")
        self.idn_var = tk.StringVar(value="-")
        self.type_var = tk.StringVar(value="unknown")
        self.status_var = tk.StringVar(value="No hay ningún instrumento conectado")

        self._action_buttons: list[ttk.Button] = []

        self._build_ui()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Instrumento", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))

        ttk.Label(
            self,
            text="Control manual y automatización según el tipo detectado.",
            foreground="#56616d",
        ).pack(anchor="w", pady=(0, 8))

        ttk.Separator(self, orient="horizontal").pack(fill="x", pady=(0, 10))

        info_frame = ttk.Frame(self)
        info_frame.pack(fill="x", pady=(0, 10))
        info_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(info_frame, text="Recurso:", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(info_frame, textvariable=self.resource_var).grid(row=0, column=1, sticky="w", padx=(8, 0))

        ttk.Label(info_frame, text="IDN:", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w")
        ttk.Label(info_frame, textvariable=self.idn_var, wraplength=820, justify="left").grid(
            row=1,
            column=1,
            sticky="w",
            padx=(8, 0),
        )

        ttk.Label(info_frame, text="Tipo:", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, sticky="w")
        ttk.Label(info_frame, textvariable=self.type_var).grid(row=2, column=1, sticky="w", padx=(8, 0))

        status = ttk.LabelFrame(self, text="Estado y resultado", style="Section.TLabelframe", padding=10)
        status.pack(fill="x", pady=(0, 10))
        ttk.Label(status, textvariable=self.status_var, justify="left", wraplength=900).pack(anchor="w")

        self.content_frame = ttk.Frame(self)
        self.content_frame.pack(fill="both", expand=True)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(1, weight=1)

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    def set_busy(self, is_busy: bool) -> None:
        state = "disabled" if is_busy else "normal"
        for button in self._action_buttons:
            button.configure(state=state)

    def set_empty_state(self) -> None:
        self.resource_var.set("-")
        self.idn_var.set("-")
        self.type_var.set("unknown")
        self.set_status("No hay ningún instrumento conectado")
        for child in self.content_frame.winfo_children():
            child.destroy()
        self._action_buttons = []

    def set_instrument(self, resource_name: str, idn: str, instrument_type: str) -> None:
        self.resource_var.set(resource_name or "-")
        self.idn_var.set(idn or "-")
        self.type_var.set(instrument_type or "unknown")
        self.set_status("Instrumento listo. Configura la automatización y ejecútala.")

        for child in self.content_frame.winfo_children():
            child.destroy()
        self._action_buttons = []

        left_col = ttk.Frame(self.content_frame)
        right_col = ttk.Frame(self.content_frame)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        left_col.grid_columnconfigure(0, weight=1)
        right_col.grid_columnconfigure(0, weight=1)

        manual = ttk.LabelFrame(
            left_col,
            text="A. Control manual del instrumento",
            style="Section.TLabelframe",
            padding=12,
        )
        manual.pack(fill="both", expand=True)
        if instrument_type == "power_supply":
            self._build_manual_power_supply(manual)
        elif instrument_type == "smu":
            self._build_manual_smu(manual)
        elif instrument_type == "oscilloscope":
            self._build_manual_oscilloscope(manual)
        elif instrument_type == "multimeter":
            self._build_manual_multimeter(manual)
        elif instrument_type == "function_generator":
            self._build_manual_function_generator(manual)
        else:
            ttk.Label(manual, text="No hay control manual disponible para este tipo en esta fase.").pack(anchor="w")

        automation = ttk.LabelFrame(
            right_col,
            text="B. Automatización específica del instrumento",
            style="Section.TLabelframe",
            padding=12,
        )
        automation.pack(fill="both", expand=True)

        if instrument_type == "power_supply":
            self._build_power_supply_form(automation)
        elif instrument_type == "smu":
            self._build_smu_form(automation)
        elif instrument_type == "oscilloscope":
            self._build_oscilloscope_form(automation)
        elif instrument_type == "multimeter":
            self._build_multimeter_form(automation)
        elif instrument_type == "function_generator":
            self._build_function_generator_form(automation)
        else:
            ttk.Label(automation, text="No hay automatización disponible para este tipo en esta fase.").pack(anchor="w")

    def _build_power_supply_form(self, parent: ttk.LabelFrame) -> None:
        vars_map = {
            "start_voltage": tk.StringVar(value="0.0"),
            "end_voltage": tk.StringVar(value="5.0"),
            "step_voltage": tk.StringVar(value="0.5"),
            "wait_s": tk.StringVar(value="0.2"),
            "enable_output_on_start": tk.BooleanVar(value=True),
            "disable_output_on_finish": tk.BooleanVar(value=True),
        }

        self._add_labeled_entry(parent, 0, "Voltaje inicial (V)", vars_map["start_voltage"])
        self._add_labeled_entry(parent, 1, "Voltaje final (V)", vars_map["end_voltage"])
        self._add_labeled_entry(parent, 2, "Paso (V)", vars_map["step_voltage"])
        self._add_labeled_entry(parent, 3, "Tiempo de espera (s)", vars_map["wait_s"])

        ttk.Checkbutton(parent, text="Activar salida al iniciar", variable=vars_map["enable_output_on_start"]).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        ttk.Checkbutton(parent, text="Desactivar salida al terminar", variable=vars_map["disable_output_on_finish"]).grid(
            row=5, column=0, columnspan=2, sticky="w"
        )

        btn = ttk.Button(
            parent,
            text="Iniciar barrido",
            command=lambda: self.on_run_power_supply({k: v.get() for k, v in vars_map.items()}),
        )
        btn.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self._action_buttons.append(btn)
        parent.grid_columnconfigure(1, weight=1)

    def _build_manual_power_supply(self, parent: ttk.LabelFrame) -> None:
        voltage_var = tk.StringVar(value="5.0")
        current_var = tk.StringVar(value="1.0")

        self._add_labeled_entry(parent, 0, "Voltaje (V)", voltage_var)
        btn_set_v = ttk.Button(
            parent,
            text="Aplicar voltaje",
            command=lambda: self.on_manual_power_supply_set_voltage({"voltage": voltage_var.get()}),
        )
        btn_set_v.grid(row=0, column=2, padx=(8, 0), sticky="ew")

        self._add_labeled_entry(parent, 1, "Límite corriente (A)", current_var)
        btn_set_i = ttk.Button(
            parent,
            text="Aplicar límite",
            command=lambda: self.on_manual_power_supply_set_current({"current_limit": current_var.get()}),
        )
        btn_set_i.grid(row=1, column=2, padx=(8, 0), sticky="ew")

        action_row = ttk.Frame(parent)
        action_row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        action_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        btn_on = ttk.Button(action_row, text="Salida ON", command=self.on_manual_power_supply_output_on)
        btn_off = ttk.Button(action_row, text="Salida OFF", command=self.on_manual_power_supply_output_off)
        btn_mv = ttk.Button(action_row, text="Leer tensión", command=self.on_manual_power_supply_measure_voltage)
        btn_mi = ttk.Button(action_row, text="Leer corriente", command=self.on_manual_power_supply_measure_current)

        btn_on.grid(row=0, column=0, padx=3, sticky="ew")
        btn_off.grid(row=0, column=1, padx=3, sticky="ew")
        btn_mv.grid(row=0, column=2, padx=3, sticky="ew")
        btn_mi.grid(row=0, column=3, padx=3, sticky="ew")

        self._action_buttons.extend([btn_set_v, btn_set_i, btn_on, btn_off, btn_mv, btn_mi])
        parent.grid_columnconfigure(1, weight=1)

    def _build_manual_multimeter(self, parent: ttk.LabelFrame) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x")
        row.grid_columnconfigure((0, 1, 2), weight=1)

        btn_v = ttk.Button(row, text="Medir tensión DC", command=self.on_manual_multimeter_measure_voltage)
        btn_i = ttk.Button(row, text="Medir corriente DC", command=self.on_manual_multimeter_measure_current)
        btn_r = ttk.Button(row, text="Medir resistencia", command=self.on_manual_multimeter_measure_resistance)

        btn_v.grid(row=0, column=0, padx=3, sticky="ew")
        btn_i.grid(row=0, column=1, padx=3, sticky="ew")
        btn_r.grid(row=0, column=2, padx=3, sticky="ew")

        self._action_buttons.extend([btn_v, btn_i, btn_r])

    def _build_manual_smu(self, parent: ttk.LabelFrame) -> None:
        source_v_var = tk.StringVar(value="1.0")
        source_i_var = tk.StringVar(value="0.001")
        current_limit_var = tk.StringVar(value="0.01")
        voltage_limit_var = tk.StringVar(value="10.0")

        self._add_labeled_entry(parent, 0, "Source voltage (V)", source_v_var)
        btn_sv = ttk.Button(
            parent,
            text="Aplicar V source",
            command=lambda: self.on_manual_smu_set_source_voltage({"voltage": source_v_var.get()}),
        )
        btn_sv.grid(row=0, column=2, padx=(8, 0), sticky="ew")

        self._add_labeled_entry(parent, 1, "Source current (A)", source_i_var)
        btn_si = ttk.Button(
            parent,
            text="Aplicar I source",
            command=lambda: self.on_manual_smu_set_source_current({"current": source_i_var.get()}),
        )
        btn_si.grid(row=1, column=2, padx=(8, 0), sticky="ew")

        self._add_labeled_entry(parent, 2, "Current limit (A)", current_limit_var)
        btn_cl = ttk.Button(
            parent,
            text="Aplicar I limit",
            command=lambda: self.on_manual_smu_set_current_limit({"current_limit": current_limit_var.get()}),
        )
        btn_cl.grid(row=2, column=2, padx=(8, 0), sticky="ew")

        self._add_labeled_entry(parent, 3, "Voltage limit (V)", voltage_limit_var)
        btn_vl = ttk.Button(
            parent,
            text="Aplicar V limit",
            command=lambda: self.on_manual_smu_set_voltage_limit({"voltage_limit": voltage_limit_var.get()}),
        )
        btn_vl.grid(row=3, column=2, padx=(8, 0), sticky="ew")

        action_row = ttk.Frame(parent)
        action_row.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        action_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        btn_on = ttk.Button(action_row, text="Output ON", command=self.on_manual_smu_output_on)
        btn_off = ttk.Button(action_row, text="Output OFF", command=self.on_manual_smu_output_off)
        btn_mv = ttk.Button(action_row, text="Medir tensión", command=self.on_manual_smu_measure_voltage)
        btn_mi = ttk.Button(action_row, text="Medir corriente", command=self.on_manual_smu_measure_current)

        btn_on.grid(row=0, column=0, padx=3, sticky="ew")
        btn_off.grid(row=0, column=1, padx=3, sticky="ew")
        btn_mv.grid(row=0, column=2, padx=3, sticky="ew")
        btn_mi.grid(row=0, column=3, padx=3, sticky="ew")

        self._action_buttons.extend([btn_sv, btn_si, btn_cl, btn_vl, btn_on, btn_off, btn_mv, btn_mi])
        parent.grid_columnconfigure(1, weight=1)

    def _build_smu_form(self, parent: ttk.LabelFrame) -> None:
        vars_map = {
            "start_voltage": tk.StringVar(value="0.0"),
            "end_voltage": tk.StringVar(value="5.0"),
            "step_voltage": tk.StringVar(value="0.5"),
            "current_limit": tk.StringVar(value="0.01"),
            "wait_s": tk.StringVar(value="0.2"),
            "enable_output_on_start": tk.BooleanVar(value=True),
            "disable_output_on_finish": tk.BooleanVar(value=True),
        }

        self._add_labeled_entry(parent, 0, "Voltaje inicial (V)", vars_map["start_voltage"])
        self._add_labeled_entry(parent, 1, "Voltaje final (V)", vars_map["end_voltage"])
        self._add_labeled_entry(parent, 2, "Paso (V)", vars_map["step_voltage"])
        self._add_labeled_entry(parent, 3, "Current limit (A)", vars_map["current_limit"])
        self._add_labeled_entry(parent, 4, "Tiempo de espera (s)", vars_map["wait_s"])

        ttk.Checkbutton(parent, text="Activar salida al iniciar", variable=vars_map["enable_output_on_start"]).grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        ttk.Checkbutton(parent, text="Desactivar salida al terminar", variable=vars_map["disable_output_on_finish"]).grid(
            row=6, column=0, columnspan=2, sticky="w"
        )

        btn = ttk.Button(
            parent,
            text="Iniciar barrido SMU",
            command=lambda: self.on_run_smu({k: v.get() for k, v in vars_map.items()}),
        )
        btn.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self._action_buttons.append(btn)
        parent.grid_columnconfigure(1, weight=1)

    def _build_manual_oscilloscope(self, parent: ttk.LabelFrame) -> None:
        channel_var = tk.StringVar(value="1")

        ttk.Label(parent, text="Canal").grid(row=0, column=0, sticky="w", pady=4)
        channel_combo = ttk.Combobox(parent, textvariable=channel_var, state="readonly", values=["1", "2", "3", "4"])
        channel_combo.grid(row=0, column=1, sticky="ew", pady=4)

        top_row = ttk.Frame(parent)
        top_row.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 4))
        top_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        btn_auto = ttk.Button(top_row, text="Autoscale", command=self.on_manual_oscilloscope_autoscale)
        btn_run = ttk.Button(top_row, text="Run", command=self.on_manual_oscilloscope_run)
        btn_stop = ttk.Button(top_row, text="Stop", command=self.on_manual_oscilloscope_stop)
        btn_single = ttk.Button(top_row, text="Single", command=self.on_manual_oscilloscope_single)
        btn_auto.grid(row=0, column=0, padx=3, sticky="ew")
        btn_run.grid(row=0, column=1, padx=3, sticky="ew")
        btn_stop.grid(row=0, column=2, padx=3, sticky="ew")
        btn_single.grid(row=0, column=3, padx=3, sticky="ew")

        meas_row = ttk.Frame(parent)
        meas_row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        meas_row.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        btn_freq = ttk.Button(meas_row, text="Medir frecuencia", command=lambda: self.on_manual_oscilloscope_measure_frequency({"channel": channel_var.get()}))
        btn_vpp = ttk.Button(meas_row, text="Medir Vpp", command=lambda: self.on_manual_oscilloscope_measure_vpp({"channel": channel_var.get()}))
        btn_vrms = ttk.Button(meas_row, text="Medir Vrms", command=lambda: self.on_manual_oscilloscope_measure_vrms({"channel": channel_var.get()}))
        btn_offset = ttk.Button(meas_row, text="Medir offset", command=lambda: self.on_manual_oscilloscope_measure_offset({"channel": channel_var.get()}))
        btn_mean = ttk.Button(meas_row, text="Medir media", command=lambda: self.on_manual_oscilloscope_measure_mean({"channel": channel_var.get()}))
        btn_freq.grid(row=0, column=0, padx=3, sticky="ew")
        btn_vpp.grid(row=0, column=1, padx=3, sticky="ew")
        btn_vrms.grid(row=0, column=2, padx=3, sticky="ew")
        btn_offset.grid(row=0, column=3, padx=3, sticky="ew")
        btn_mean.grid(row=0, column=4, padx=3, sticky="ew")

        self._action_buttons.extend([btn_auto, btn_run, btn_stop, btn_single, btn_freq, btn_vpp, btn_vrms, btn_offset, btn_mean])
        parent.grid_columnconfigure(1, weight=1)

    def _build_oscilloscope_form(self, parent: ttk.LabelFrame) -> None:
        channel_var = tk.StringVar(value="1")
        acquisition_mode_var = tk.StringVar(value="manual")
        interval_var = tk.StringVar(value="0.5")
        samples_var = tk.StringVar(value="10")

        ttk.Label(parent, text="Canal").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Combobox(parent, textvariable=channel_var, state="readonly", values=["1", "2", "3", "4"]).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Label(parent, text="Modo intervalo").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Combobox(
            parent,
            textvariable=acquisition_mode_var,
            state="readonly",
            values=["manual", "auto"],
        ).grid(row=1, column=1, sticky="ew", pady=4)
        self._add_labeled_entry(parent, 2, "Intervalo manual (s)", interval_var)
        self._add_labeled_entry(parent, 3, "Número de muestras", samples_var)
        ttk.Label(parent, text="Se guardan en cada muestra: frecuencia, Vpp, Vrms, offset y media.", foreground="#56616d").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(4, 0)
        )

        btn = ttk.Button(
            parent,
            text="Iniciar adquisición osciloscopio",
            command=lambda: self.on_run_oscilloscope(
                {
                    "channel": channel_var.get(),
                    "acquisition_mode": acquisition_mode_var.get(),
                    "interval_s": interval_var.get(),
                    "num_samples": samples_var.get(),
                }
            ),
        )
        btn.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self._action_buttons.append(btn)
        parent.grid_columnconfigure(1, weight=1)

    def _build_manual_function_generator(self, parent: ttk.LabelFrame) -> None:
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
            ttk.Entry(container, textvariable=var, width=12).grid(row=row, column=col * 2 + 1, sticky="ew", padx=(0, 10), pady=3)

        ttk.Label(parent, text="Canal").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Combobox(parent, textvariable=channel_var, state="readonly", values=["1", "2"], width=8).grid(
            row=0, column=1, sticky="ew", padx=(0, 10), pady=3
        )
        ttk.Label(parent, text="Forma de onda").grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)
        waveform_combo = ttk.Combobox(
            parent,
            textvariable=waveform_var,
            state="readonly",
            values=["SINE", "SQUARE", "TRIANGLE", "RAMP", "PULSE"],
        )
        waveform_combo.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=3)

        ttk.Label(parent, text="Carga salida").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Combobox(parent, textvariable=output_load_var, state="readonly", values=["High-Z / INF", "50 Ω"], width=12).grid(
            row=1, column=1, sticky="ew", padx=(0, 10), pady=3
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
            command=lambda: self.on_manual_function_generator_apply(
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
                }
            ),
        )
        btn_apply.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(8, 0))

        out_row = ttk.Frame(parent)
        out_row.grid(row=6, column=0, columnspan=4, sticky="ew", pady=(8, 0))
        out_row.grid_columnconfigure((0, 1), weight=1)

        btn_on = ttk.Button(
            out_row,
            text="Salida ON",
            command=lambda: self.on_manual_function_generator_output_on({"channel": channel_var.get(), "output_load": output_load_var.get()}),
        )
        btn_off = ttk.Button(
            out_row,
            text="Salida OFF",
            command=lambda: self.on_manual_function_generator_output_off({"channel": channel_var.get()}),
        )
        btn_on.grid(row=0, column=0, padx=3, sticky="ew")
        btn_off.grid(row=0, column=1, padx=3, sticky="ew")

        self._action_buttons.extend([btn_apply, btn_on, btn_off])
        parent.grid_columnconfigure((1, 3), weight=1)

    def _build_multimeter_form(self, parent: ttk.LabelFrame) -> None:
        mode_var = tk.StringVar(value="voltage_dc")
        interval_var = tk.StringVar(value="0.5")
        samples_var = tk.StringVar(value="10")

        ttk.Label(parent, text="Modo de medida").grid(row=0, column=0, sticky="w", pady=4)
        mode_combo = ttk.Combobox(
            parent,
            textvariable=mode_var,
            state="readonly",
            values=["voltage_dc", "current_dc", "resistance"],
        )
        mode_combo.grid(row=0, column=1, sticky="ew", pady=4)

        self._add_labeled_entry(parent, 1, "Intervalo (s)", interval_var)
        self._add_labeled_entry(parent, 2, "Número de muestras", samples_var)

        btn = ttk.Button(
            parent,
            text="Iniciar adquisición",
            command=lambda: self.on_run_multimeter(
                {
                    "mode": mode_var.get(),
                    "interval_s": interval_var.get(),
                    "num_samples": samples_var.get(),
                }
            ),
        )
        btn.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self._action_buttons.append(btn)
        parent.grid_columnconfigure(1, weight=1)

    def _build_function_generator_form(self, parent: ttk.LabelFrame) -> None:
        vars_map = {
            "channel": tk.StringVar(value="1"),
            "waveform": tk.StringVar(value="SINE"),
            "start_frequency": tk.StringVar(value="1000"),
            "end_frequency": tk.StringVar(value="5000"),
            "step_frequency": tk.StringVar(value="1000"),
            "amplitude": tk.StringVar(value="1.0"),
            "offset": tk.StringVar(value="0.0"),
            "wait_s": tk.StringVar(value="0.2"),
            "enable_output_on_start": tk.BooleanVar(value=True),
            "disable_output_on_finish": tk.BooleanVar(value=True),
        }

        def add_compact_entry(row: int, col: int, label: str, var: tk.StringVar) -> None:
            ttk.Label(parent, text=label).grid(row=row, column=col * 2, sticky="w", padx=(0, 6), pady=3)
            ttk.Entry(parent, textvariable=var, width=12).grid(row=row, column=col * 2 + 1, sticky="ew", padx=(0, 10), pady=3)

        ttk.Label(parent, text="Canal").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        ttk.Combobox(parent, textvariable=vars_map["channel"], state="readonly", values=["1", "2"], width=8).grid(
            row=0, column=1, sticky="ew", padx=(0, 10), pady=3
        )

        ttk.Label(parent, text="Forma de onda").grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)
        waveform_combo = ttk.Combobox(
            parent,
            textvariable=vars_map["waveform"],
            state="readonly",
            values=["SINE", "SQUARE", "TRIANGLE", "RAMP", "PULSE"],
        )
        waveform_combo.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=3)

        add_compact_entry(1, 0, "Frec. inicial (Hz)", vars_map["start_frequency"])
        add_compact_entry(1, 1, "Frec. final (Hz)", vars_map["end_frequency"])
        add_compact_entry(2, 0, "Paso (Hz)", vars_map["step_frequency"])
        add_compact_entry(2, 1, "Amplitud (V)", vars_map["amplitude"])
        add_compact_entry(3, 0, "Offset (V)", vars_map["offset"])
        add_compact_entry(3, 1, "Espera (s)", vars_map["wait_s"])

        ttk.Checkbutton(parent, text="Activar salida al iniciar", variable=vars_map["enable_output_on_start"]).grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        ttk.Checkbutton(parent, text="Desactivar salida al terminar", variable=vars_map["disable_output_on_finish"]).grid(
            row=4, column=2, columnspan=2, sticky="w", pady=(6, 0)
        )

        btn = ttk.Button(
            parent,
            text="Iniciar barrido",
            command=lambda: self.on_run_function_generator({k: v.get() for k, v in vars_map.items()}),
        )
        btn.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(10, 0))
        self._action_buttons.append(btn)
        parent.grid_columnconfigure((1, 3), weight=1)

    @staticmethod
    def _add_labeled_entry(parent: ttk.LabelFrame, row: int, label: str, var: tk.StringVar) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=4)
        ttk.Entry(parent, textvariable=var).grid(row=row, column=1, sticky="ew", pady=4)
