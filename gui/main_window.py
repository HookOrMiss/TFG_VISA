"""Ventana principal con navegación por vistas y flujo claro de uso."""

from __future__ import annotations

import logging
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from automation.experiment_controller import ExperimentController
from core.config_manager import ConfigManager
from core.utils import classify_instrument_type
from core.visa_manager import VisaManager
from gui.dual_manual_view import DualManualView
from gui.home_view import HomeView
from gui.instrument_automation_presenter import InstrumentAutomationPresenter
from gui.instrument_manual_presenter import InstrumentManualPresenter
from gui.instrument_view import InstrumentView
from gui.log_panel import LogPanel
from gui.settings_view import SettingsView
from instruments import InstrumentDriverFactory


class MainWindow:
    def __init__(self, root: tk.Tk, config_manager: ConfigManager, logger: logging.Logger):
        self.root = root
        self.config_manager = config_manager
        self.logger = logger
        self.config = self.config_manager.load()

        self.visa_manager = self._build_visa_manager()
        self.experiment_controller = self._build_experiment_controller()

        self.current_session = None
        self.current_instrument = None
        self.current_resource: str | None = None
        self.current_idn = "-"
        self.current_type = "unknown"
        self.scanned_resources: list[str] = []
        self.dual_contexts: dict[str, dict[str, object]] = {}
        self.dual_presenters: dict[str, InstrumentManualPresenter] = {}

        self.nav_buttons: dict[str, ttk.Button] = {}
        self.views: dict[str, ttk.Frame] = {}
        self.active_view = "home"
        self.automation_presenter: InstrumentAutomationPresenter | None = None
        self.manual_presenter: InstrumentManualPresenter | None = None

        self._configure_styles()

        self.main_frame = ttk.Frame(root, padding=12, style="App.TFrame")
        self.main_frame.pack(fill="both", expand=True)

        self._build_layout()
        self._show_view("home")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        palette = {
            "app_bg": "#f3f5f7",
            "card_bg": "#ffffff",
            "text": "#111827",
            "muted": "#5f6b77",
        }

        self.root.configure(background=palette["app_bg"])

        style.configure("App.TFrame", background=palette["app_bg"])
        style.configure("Card.TFrame", background=palette["card_bg"])
        style.configure("TopBar.TFrame", background=palette["card_bg"])
        style.configure("TopBarTitle.TLabel", background=palette["card_bg"], foreground=palette["text"], font=("Segoe UI", 13, "bold"))
        style.configure("TopBarSub.TLabel", background=palette["card_bg"], foreground=palette["muted"], font=("Segoe UI", 9))

        style.configure("Nav.TButton", padding=(12, 7))
        style.configure("Section.TLabelframe", padding=10)
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))

    def _build_visa_manager(self) -> VisaManager:
        return VisaManager(
            logger=self.logger,
            timeout_ms=int(self.config.get("visa_timeout_ms", 3000)),
            use_mock_when_no_visa=False,
            force_mock_backend=bool(self.config.get("force_mock_backend", False)),
            mock_resources=dict(self.config.get("mock_resources", {})),
        )

    def _build_experiment_controller(self) -> ExperimentController:
        export_dir = Path(self.config.get("export_dir", "data/exports"))
        if not export_dir.is_absolute():
            export_dir = Path.cwd() / export_dir
        return ExperimentController(logger=self.logger, output_dir=export_dir)

    def _build_layout(self) -> None:
        self._build_navbar()

        content_card = ttk.Frame(self.main_frame, style="Card.TFrame", padding=(14, 12))
        content_card.pack(fill="both", expand=True)

        self.content_frame = ttk.Frame(content_card, style="Card.TFrame")
        self.content_frame.pack(fill="both", expand=True)

        self.home_view = HomeView(
            self.content_frame,
            on_scan=self.scan_resources,
            on_select_resource=self.select_resource,
            on_identify=self.identify_selected_resource,
            on_open_instrument=self.open_instrument_view,
            on_open_dual_manual=self.open_dual_manual_view,
        )
        self.dual_manual_view = DualManualView(self.content_frame, on_action=self._on_dual_manual_action)
        self.instrument_view = InstrumentView(
            self.content_frame,
            on_manual_power_supply_set_voltage=self._on_manual_power_supply_set_voltage,
            on_manual_power_supply_set_current=self._on_manual_power_supply_set_current,
            on_manual_power_supply_output_on=self._on_manual_power_supply_output_on,
            on_manual_power_supply_output_off=self._on_manual_power_supply_output_off,
            on_manual_power_supply_measure_voltage=self._on_manual_power_supply_measure_voltage,
            on_manual_power_supply_measure_current=self._on_manual_power_supply_measure_current,
            on_manual_multimeter_measure_voltage=self._on_manual_multimeter_measure_voltage,
            on_manual_multimeter_measure_current=self._on_manual_multimeter_measure_current,
            on_manual_multimeter_measure_resistance=self._on_manual_multimeter_measure_resistance,
            on_manual_smu_set_source_voltage=self._on_manual_smu_set_source_voltage,
            on_manual_smu_set_source_current=self._on_manual_smu_set_source_current,
            on_manual_smu_set_current_limit=self._on_manual_smu_set_current_limit,
            on_manual_smu_set_voltage_limit=self._on_manual_smu_set_voltage_limit,
            on_manual_smu_output_on=self._on_manual_smu_output_on,
            on_manual_smu_output_off=self._on_manual_smu_output_off,
            on_manual_smu_measure_voltage=self._on_manual_smu_measure_voltage,
            on_manual_smu_measure_current=self._on_manual_smu_measure_current,
            on_manual_oscilloscope_autoscale=self._on_manual_oscilloscope_autoscale,
            on_manual_oscilloscope_run=self._on_manual_oscilloscope_run,
            on_manual_oscilloscope_stop=self._on_manual_oscilloscope_stop,
            on_manual_oscilloscope_single=self._on_manual_oscilloscope_single,
            on_manual_oscilloscope_measure_frequency=self._on_manual_oscilloscope_measure_frequency,
            on_manual_oscilloscope_measure_vpp=self._on_manual_oscilloscope_measure_vpp,
            on_manual_oscilloscope_measure_vrms=self._on_manual_oscilloscope_measure_vrms,
            on_manual_oscilloscope_measure_mean=self._on_manual_oscilloscope_measure_mean,
            on_manual_oscilloscope_measure_offset=self._on_manual_oscilloscope_measure_offset,
            on_manual_function_generator_apply=self._on_manual_function_generator_apply,
            on_manual_function_generator_output_on=self._on_manual_function_generator_output_on,
            on_manual_function_generator_output_off=self._on_manual_function_generator_output_off,
            on_run_power_supply=self._on_run_power_supply,
            on_run_smu=self._on_run_smu,
            on_run_multimeter=self._on_run_multimeter,
            on_run_oscilloscope=self._on_run_oscilloscope,
            on_run_function_generator=self._on_run_function_generator,
        )
        self.settings_view = SettingsView(
            self.content_frame,
            export_dir=self.config.get("export_dir", "data/exports"),
            timeout_ms=int(self.config.get("visa_timeout_ms", 3000)),
            force_mock=bool(self.config.get("force_mock_backend", False)),
            log_level=str(self.config.get("log_level", "INFO")),
            on_save=self.save_settings,
        )

        self.automation_presenter = InstrumentAutomationPresenter(
            logger=self.logger,
            controller=self.experiment_controller,
            get_context=self._get_automation_context,
            post_to_ui=lambda fn: self.root.after(0, fn),
            on_status=self.instrument_view.set_status,
            on_result=self._on_automation_result,
            on_error=self._on_automation_error,
            on_busy_changed=self.instrument_view.set_busy,
            config_manager=self.config_manager,
        )

        self.manual_presenter = InstrumentManualPresenter(
            logger=self.logger,
            get_context=self._get_automation_context,
            post_to_ui=lambda fn: self.root.after(0, fn),
            on_status=self.instrument_view.set_status,
            on_result=self._on_manual_result,
            on_error=self._on_manual_error,
            on_busy_changed=self.instrument_view.set_busy,
        )

        self.views = {
            "home": self.home_view,
            "instrument": self.instrument_view,
            "dual_manual": self.dual_manual_view,
            "settings": self.settings_view,
        }

        for view in self.views.values():
            view.pack_forget()

        self.instrument_view.set_empty_state()
        self._refresh_instrument_nav_state()

        self.log_panel = LogPanel(self.main_frame, logger=self.logger)
        self.log_panel.pack(fill="x", expand=False, pady=(10, 0))

    def _build_navbar(self) -> None:
        nav = ttk.Frame(self.main_frame, style="TopBar.TFrame", padding=(12, 10))
        nav.pack(fill="x", pady=(0, 10))

        title_block = ttk.Frame(nav, style="TopBar.TFrame")
        title_block.pack(side="left", padx=(0, 16))
        ttk.Label(title_block, text="TFG VISA Platform", style="TopBarTitle.TLabel").pack(anchor="w")
        ttk.Label(title_block, text="Automatización y control VISA", style="TopBarSub.TLabel").pack(anchor="w")

        self.nav_buttons["home"] = ttk.Button(
            nav,
            text="Inicio",
            style="Nav.TButton",
            command=lambda: self._show_view("home"),
        )
        self.nav_buttons["home"].pack(side="left", padx=4)

        self.nav_buttons["instrument"] = ttk.Button(
            nav,
            text="Instrumento",
            style="Nav.TButton",
            command=lambda: self._show_view("instrument"),
        )
        self.nav_buttons["instrument"].pack(side="left", padx=4)

        self.nav_buttons["dual_manual"] = ttk.Button(
            nav,
            text="Control dual",
            style="Nav.TButton",
            command=lambda: self._show_view("dual_manual"),
        )
        self.nav_buttons["dual_manual"].pack(side="left", padx=4)

        self.nav_buttons["settings"] = ttk.Button(
            nav,
            text="Ajustes",
            style="Nav.TButton",
            command=lambda: self._show_view("settings"),
        )
        self.nav_buttons["settings"].pack(side="left", padx=4)

        ttk.Separator(self.main_frame, orient="horizontal").pack(fill="x", pady=(0, 6))

    def _show_view(self, view_name: str) -> None:
        if view_name == "instrument" and self.current_session is None:
            messagebox.showinfo("Instrumento", "No hay ningún instrumento conectado")
            return
        if view_name == "dual_manual" and len(self.dual_contexts) < 2:
            messagebox.showinfo("Control dual", "Configura primero dos instrumentos desde Inicio > Control dual.")
            return

        for view in self.views.values():
            view.pack_forget()

        self.views[view_name].pack(fill="both", expand=True)
        self.active_view = view_name

    def _refresh_instrument_nav_state(self) -> None:
        state = "normal" if self.current_session is not None else "disabled"
        self.nav_buttons["instrument"].configure(state=state)
        if "dual_manual" in self.nav_buttons:
            self.nav_buttons["dual_manual"].configure(state="normal" if len(self.dual_contexts) >= 2 else "disabled")

    def open_instrument_view(self) -> None:
        if self.current_session is None:
            messagebox.showinfo("Instrumento", "No hay ningún instrumento conectado")
            return
        self._show_view("instrument")

    def scan_resources(self) -> None:
        def worker() -> None:
            try:
                resources = self.visa_manager.list_resources()
                filtered = []
                for r in resources:
                    if not r or r.startswith("ASRL"):
                        continue
                    try:
                        inst = self.visa_manager.connect(r)
                        idn = self.visa_manager.query(inst, "*IDN?")
                        self.visa_manager.close(inst)
                        if idn and idn != "OK":
                            filtered.append(r)
                    except Exception:
                        continue
                self.scanned_resources = filtered
                self.root.after(0, lambda: self.home_view.set_resources(filtered))
                backend = "mock" if self.visa_manager.is_mock_backend else "real"
                self.logger.info("Escaneo completado (%s). Recursos detectados: %d", backend, len(filtered))
            except Exception as exc:
                self.logger.exception("Error escaneando recursos VISA")
                self.root.after(0, lambda: messagebox.showerror("Error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def open_dual_manual_view(self, selected_resource: str | None) -> None:
        if len(self.scanned_resources) < 2:
            messagebox.showinfo("Control dual", "Escanea al menos dos instrumentos para usar el control dual.")
            return
        if self.current_session is None or self.current_resource is None or self.current_type == "unknown":
            messagebox.showinfo(
                "Control dual",
                "Primero selecciona e identifica el instrumento principal. Después elige el segundo instrumento.",
            )
            return

        first_resource = self.current_resource
        candidates = [resource for resource in self.scanned_resources if resource != first_resource]
        if not candidates:
            messagebox.showinfo("Control dual", "No hay otro recurso distinto disponible para conectar.")
            return

        second_context = self._ask_second_dual_resource(candidates, selected_resource)
        if not second_context:
            return

        self._start_dual_manual(first_resource, second_context)

    def select_resource(self, resource_name: str | None) -> None:
        if not resource_name:
            return

        def worker() -> None:
            try:
                if self.current_resource == resource_name and self.current_session is not None:
                    return

                self.root.after(0, self._close_dual_contexts)
                if self.current_session is not None:
                    self.visa_manager.close(self.current_session)

                session = self.visa_manager.connect(resource_name)
                self.current_session = session
                self.current_instrument = None
                self.current_resource = resource_name
                self.current_idn = "-"
                self.current_type = "unknown"

                self.root.after(
                    0,
                    lambda: self.home_view.set_resource_info(
                        resource_name=resource_name,
                        status="Conectado · pendiente de identificar",
                        idn="-",
                        instrument_type="unknown",
                    ),
                )
                self.root.after(0, self._refresh_instrument_nav_state)
                self.logger.info("Recurso seleccionado y conectado: %s", resource_name)
            except Exception as exc:
                self.logger.exception("Error conectando recurso seleccionado")
                self.current_session = None
                self.current_instrument = None
                self.current_resource = None
                self.current_idn = "-"
                self.current_type = "unknown"
                self.root.after(0, lambda: self.home_view.set_resource_info(resource_name, "Error de conexión", "-", "unknown"))
                self.root.after(0, lambda: messagebox.showerror("Error de conexión", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _ask_second_dual_resource(self, candidates: list[str], selected_resource: str | None) -> dict[str, object] | None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Seleccionar e identificar segundo instrumento")
        dialog.geometry("620x310")
        dialog.resizable(False, False)
        dialog.grab_set()

        ttk.Label(dialog, text="Selecciona el segundo instrumento para control manual dual:").pack(
            anchor="w", padx=12, pady=(12, 6)
        )
        selected = tk.StringVar(value=selected_resource if selected_resource in candidates else candidates[0])
        combo = ttk.Combobox(dialog, textvariable=selected, values=candidates, state="readonly", width=72)
        combo.pack(fill="x", padx=12, pady=(0, 12))

        info_frame = ttk.LabelFrame(dialog, text="Identificación", style="Section.TLabelframe", padding=10)
        info_frame.pack(fill="x", padx=12, pady=(0, 10))
        info_frame.grid_columnconfigure(1, weight=1)

        status_var = tk.StringVar(value="Pendiente de identificar")
        idn_var = tk.StringVar(value="-")
        type_var = tk.StringVar(value="-")
        ttk.Label(info_frame, text="Estado:", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="nw", pady=3)
        ttk.Label(info_frame, textvariable=status_var, wraplength=470, justify="left").grid(row=0, column=1, sticky="nw", padx=(8, 0), pady=3)
        ttk.Label(info_frame, text="IDN:", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="nw", pady=3)
        ttk.Label(info_frame, textvariable=idn_var, wraplength=470, justify="left").grid(row=1, column=1, sticky="nw", padx=(8, 0), pady=3)
        ttk.Label(info_frame, text="Tipo:", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, sticky="nw", pady=3)
        ttk.Label(info_frame, textvariable=type_var, wraplength=470, justify="left").grid(row=2, column=1, sticky="nw", padx=(8, 0), pady=3)

        result: dict[str, object] = {}
        identified_context: dict[str, object] = {}
        buttons = ttk.Frame(dialog)
        buttons.pack(fill="x", padx=12, pady=(8, 0))
        buttons.grid_columnconfigure((0, 1, 2), weight=1)

        def reset_identification(_event: tk.Event | None = None) -> None:
            identified_context.clear()
            result.clear()
            status_var.set("Pendiente de identificar")
            idn_var.set("-")
            type_var.set("-")
            accept_button.configure(state="disabled")

        def identify() -> None:
            resource_name = selected.get()
            if not resource_name:
                return
            try:
                status_var.set("Identificando...")
                dialog.update_idletasks()
                context = self._connect_and_identify_context(resource_name)
                old_session = identified_context.get("session")
                if old_session is not None and old_session is not context.get("session"):
                    self.visa_manager.close(old_session)
                identified_context.clear()
                identified_context.update(context)
                idn_var.set(str(context.get("idn", "-")))
                type_var.set(str(context.get("instrument_type", "unknown")))
                status_var.set("Identificado correctamente")
                accept_button.configure(state="normal")
            except Exception as exc:
                self.logger.exception("Error identificando segundo instrumento para control dual")
                old_session = identified_context.get("session")
                if old_session is not None:
                    self.visa_manager.close(old_session)
                identified_context.clear()
                accept_button.configure(state="disabled")
                status_var.set(f"Error identificando: {exc}")
                idn_var.set("-")
                type_var.set("-")

        def accept() -> None:
            if not identified_context:
                messagebox.showwarning("Control dual", "Identifica primero el segundo instrumento.")
                return
            result["context"] = dict(identified_context)
            dialog.destroy()

        def cancel() -> None:
            session = identified_context.get("session")
            if session is not None:
                self.visa_manager.close(session)
            dialog.destroy()

        identify_button = ttk.Button(buttons, text="Identificar instrumento", command=identify)
        accept_button = ttk.Button(buttons, text="Aceptar", command=accept, state="disabled")
        cancel_button = ttk.Button(buttons, text="Cancelar", command=cancel)
        identify_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        accept_button.grid(row=0, column=1, sticky="ew", padx=6)
        cancel_button.grid(row=0, column=2, sticky="ew", padx=(6, 0))
        combo.bind("<<ComboboxSelected>>", reset_identification)
        dialog.bind("<Return>", lambda _event: identify() if not identified_context else accept())
        dialog.bind("<Escape>", lambda _event: cancel())
        dialog.wait_window()
        return result.get("context") if "context" in result else None

    def _start_dual_manual(self, first_resource: str, second_context: dict[str, object]) -> None:
        def worker() -> None:
            try:
                first_context = self._build_dual_context_from_current(first_resource)
                self.dual_contexts = {"A": first_context, "B": second_context}
                self.dual_presenters = {
                    "A": self._build_dual_presenter("A"),
                    "B": self._build_dual_presenter("B"),
                }
                self.root.after(0, lambda: self._show_dual_contexts(first_context, second_context))
                self.logger.info("Control dual preparado: A=%s | B=%s", first_resource, second_context.get("resource_name"))
            except Exception as exc:
                self.logger.exception("Error preparando control dual")
                self.root.after(0, lambda: messagebox.showerror("Control dual", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _build_dual_context_from_current(self, resource_name: str) -> dict[str, object]:
        if self.current_session is None or self.current_resource != resource_name:
            raise RuntimeError("El instrumento principal ya no coincide con el seleccionado.")
        return {
            "session": self.current_session,
            "instrument": self.current_instrument,
            "resource_name": self.current_resource,
            "instrument_type": self.current_type,
            "idn": self.current_idn,
        }

    def _connect_and_identify_context(self, resource_name: str) -> dict[str, object]:
        session = self.visa_manager.connect(resource_name)
        idn = self.visa_manager.query(session, "*IDN?")
        instrument_type = classify_instrument_type(idn)
        instrument = InstrumentDriverFactory.create_from_idn(
            session=session,
            resource_name=resource_name,
            idn=idn,
            logger=self.logger,
        )
        return {
            "session": session,
            "instrument": instrument,
            "resource_name": resource_name,
            "instrument_type": instrument_type,
            "idn": idn,
        }

    def _build_dual_presenter(self, slot: str) -> InstrumentManualPresenter:
        return InstrumentManualPresenter(
            logger=self.logger,
            get_context=lambda slot=slot: self.dual_contexts.get(slot, {}),
            post_to_ui=lambda fn: self.root.after(0, fn),
            on_status=lambda message, slot=slot: self.dual_manual_view.set_slot_status(slot, message),
            on_result=lambda message, slot=slot: self._on_dual_manual_result(slot, message),
            on_error=lambda message, slot=slot: self._on_dual_manual_error(slot, message),
            on_busy_changed=lambda is_busy, slot=slot: self.dual_manual_view.set_slot_busy(slot, is_busy),
        )

    def _show_dual_contexts(self, first_context: dict[str, object], second_context: dict[str, object]) -> None:
        self.dual_manual_view.set_slot(
            "A",
            str(first_context.get("resource_name", "-")),
            str(first_context.get("idn", "-")),
            str(first_context.get("instrument_type", "unknown")),
        )
        self.dual_manual_view.set_slot(
            "B",
            str(second_context.get("resource_name", "-")),
            str(second_context.get("idn", "-")),
            str(second_context.get("instrument_type", "unknown")),
        )
        self._refresh_instrument_nav_state()
        self._show_view("dual_manual")

    def _on_dual_manual_action(self, slot: str, action: str, payload: dict[str, object] | None = None) -> None:
        presenter = self.dual_presenters.get(slot)
        if presenter is None:
            messagebox.showerror("Control dual", f"El instrumento {slot} no está preparado.")
            return

        dispatch = {
            "apply_power_supply_voltage": presenter.apply_power_supply_voltage,
            "apply_power_supply_current_limit": presenter.apply_power_supply_current_limit,
            "power_supply_output_on": presenter.power_supply_output_on,
            "power_supply_output_off": presenter.power_supply_output_off,
            "power_supply_measure_voltage": presenter.power_supply_measure_voltage,
            "power_supply_measure_current": presenter.power_supply_measure_current,
            "multimeter_measure_voltage_dc": presenter.multimeter_measure_voltage_dc,
            "multimeter_measure_current_dc": presenter.multimeter_measure_current_dc,
            "multimeter_measure_resistance": presenter.multimeter_measure_resistance,
            "smu_set_source_voltage": presenter.smu_set_source_voltage,
            "smu_set_source_current": presenter.smu_set_source_current,
            "smu_set_current_limit": presenter.smu_set_current_limit,
            "smu_set_voltage_limit": presenter.smu_set_voltage_limit,
            "smu_output_on": presenter.smu_output_on,
            "smu_output_off": presenter.smu_output_off,
            "smu_measure_voltage": presenter.smu_measure_voltage,
            "smu_measure_current": presenter.smu_measure_current,
            "oscilloscope_autoscale": presenter.oscilloscope_autoscale,
            "oscilloscope_run": presenter.oscilloscope_run,
            "oscilloscope_stop": presenter.oscilloscope_stop,
            "oscilloscope_single": presenter.oscilloscope_single,
            "oscilloscope_measure_frequency": presenter.oscilloscope_measure_frequency,
            "oscilloscope_measure_vpp": presenter.oscilloscope_measure_vpp,
            "oscilloscope_measure_vrms": presenter.oscilloscope_measure_vrms,
            "oscilloscope_measure_mean": presenter.oscilloscope_measure_mean,
            "oscilloscope_measure_offset": presenter.oscilloscope_measure_offset,
            "function_generator_apply_config": presenter.function_generator_apply_config,
            "function_generator_output_on": presenter.function_generator_output_on,
            "function_generator_output_off": presenter.function_generator_output_off,
        }
        handler = dispatch.get(action)
        if handler is None:
            messagebox.showerror("Control dual", f"Acción no soportada: {action}")
            return

        if payload is None:
            handler()
        else:
            handler(payload)

    def _on_dual_manual_result(self, slot: str, message: str) -> None:
        prefixed = f"Instrumento {slot}: {message}"
        self.dual_manual_view.set_slot_status(slot, message)
        self.logger.info(prefixed)

    def _on_dual_manual_error(self, slot: str, message: str) -> None:
        prefixed = f"Instrumento {slot}: {message}"
        self.dual_manual_view.set_slot_status(slot, message)
        self.logger.error(prefixed)
        messagebox.showerror("Control manual dual", prefixed)

    def _close_dual_contexts(self) -> None:
        for slot, context in list(self.dual_contexts.items()):
            session = context.get("session")
            if session is not None and session is not self.current_session:
                try:
                    self.visa_manager.close(session)
                except Exception as exc:
                    self.logger.warning("No se pudo cerrar sesión dual %s: %s", slot, exc)
        self.dual_contexts = {}
        self.dual_presenters = {}
        self._refresh_instrument_nav_state()

    def identify_selected_resource(self, resource_name: str | None) -> None:
        if not resource_name:
            messagebox.showwarning("Selección requerida", "Selecciona un recurso VISA primero.")
            return

        def worker() -> None:
            try:
                if self.current_session is None or self.current_resource != resource_name:
                    self.root.after(0, self._close_dual_contexts)
                    if self.current_session is not None:
                        self.visa_manager.close(self.current_session)
                    self.current_session = self.visa_manager.connect(resource_name)
                    self.current_resource = resource_name

                idn = self.visa_manager.query(self.current_session, "*IDN?")
                inferred_type = classify_instrument_type(idn)
                resolved_driver = InstrumentDriverFactory.create_from_idn(
                    session=self.current_session,
                    resource_name=resource_name,
                    idn=idn,
                    logger=self.logger,
                )

                self.current_idn = idn
                self.current_type = inferred_type
                self.current_instrument = resolved_driver

                self.root.after(
                    0,
                    lambda: self.home_view.set_resource_info(
                        resource_name=resource_name,
                        status="Conectado",
                        idn=idn,
                        instrument_type=inferred_type,
                    ),
                )
                self.root.after(0, self._refresh_instrument_nav_state)
                self.root.after(0, lambda: self.instrument_view.set_instrument(resource_name, idn, inferred_type))
                if resolved_driver is not None:
                    self.logger.info(
                        "Instrumento identificado: %s | %s | %s | driver=%s",
                        resource_name,
                        idn,
                        inferred_type,
                        resolved_driver.__class__.__name__,
                    )
                else:
                    self.logger.info("Instrumento identificado: %s | %s | %s", resource_name, idn, inferred_type)
            except Exception as exc:
                self.logger.exception("Error identificando recurso")
                self.root.after(0, lambda: messagebox.showerror("Error de identificación", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def save_settings(
        self,
        export_dir: str,
        timeout_ms_text: str,
        force_mock: bool,
        log_level: str,
    ) -> None:
        if not export_dir:
            messagebox.showwarning("Ajuste inválido", "La carpeta de exportación no puede estar vacía.")
            return

        try:
            timeout_ms = int(timeout_ms_text)
            if timeout_ms <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Ajuste inválido", "El timeout VISA debe ser un entero positivo.")
            return

        self.config["export_dir"] = export_dir
        self.config["visa_timeout_ms"] = timeout_ms
        self.config["use_mock_when_no_visa"] = False
        self.config["force_mock_backend"] = bool(force_mock)
        self.config["log_level"] = log_level if log_level in {"DEBUG", "INFO", "WARNING", "ERROR"} else "INFO"
        self.config.pop("theme", None)
        self.config.pop("language", None)
        self.config_manager.save(self.config)
        self.logger.setLevel(getattr(logging, self.config["log_level"], logging.INFO))

        if self.current_session is not None:
            self._close_dual_contexts()
            self.visa_manager.close(self.current_session)
            self.current_session = None
            self.current_instrument = None
            self.current_resource = None
            self.current_idn = "-"
            self.current_type = "unknown"
            self.home_view.set_resource_info("-", "Desconectado", "-", "-")
            self.instrument_view.set_empty_state()

        self.visa_manager = self._build_visa_manager()
        self.experiment_controller = self._build_experiment_controller()
        if self.automation_presenter is not None:
            self.automation_presenter.controller = self.experiment_controller
        self._configure_styles()
        self._refresh_instrument_nav_state()
        self.logger.info(
            "Ajustes guardados. export_dir=%s | visa_timeout_ms=%d | log_level=%s",
            export_dir,
            timeout_ms,
            self.config["log_level"],
        )
        self.logger.info("Ajuste extra: force_mock_backend=%s", force_mock)
        messagebox.showinfo("Ajustes", "Configuración guardada correctamente.")

    def _on_run_power_supply(self, payload: dict[str, object]) -> None:
        if self.automation_presenter is None:
            return
        self.automation_presenter.run_power_supply_sweep(payload)

    def _on_run_multimeter(self, payload: dict[str, object]) -> None:
        if self.automation_presenter is None:
            return
        self.automation_presenter.run_multimeter_acquisition(payload)

    def _on_run_smu(self, payload: dict[str, object]) -> None:
        if self.automation_presenter is None:
            return
        self.automation_presenter.run_smu_voltage_sweep(payload)

    def _on_run_oscilloscope(self, payload: dict[str, object]) -> None:
        if self.automation_presenter is None:
            return
        self.automation_presenter.run_oscilloscope_measurement(payload)

    def _on_run_function_generator(self, payload: dict[str, object]) -> None:
        if self.automation_presenter is None:
            return
        self.automation_presenter.run_function_generator_sweep(payload)

    def _on_manual_power_supply_set_voltage(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.apply_power_supply_voltage(payload)

    def _on_manual_power_supply_set_current(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.apply_power_supply_current_limit(payload)

    def _on_manual_power_supply_output_on(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.power_supply_output_on()

    def _on_manual_power_supply_output_off(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.power_supply_output_off()

    def _on_manual_power_supply_measure_voltage(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.power_supply_measure_voltage()

    def _on_manual_power_supply_measure_current(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.power_supply_measure_current()

    def _on_manual_multimeter_measure_voltage(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.multimeter_measure_voltage_dc()

    def _on_manual_multimeter_measure_current(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.multimeter_measure_current_dc()

    def _on_manual_multimeter_measure_resistance(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.multimeter_measure_resistance()

    def _on_manual_smu_set_source_voltage(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_set_source_voltage(payload)

    def _on_manual_smu_set_source_current(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_set_source_current(payload)

    def _on_manual_smu_set_current_limit(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_set_current_limit(payload)

    def _on_manual_smu_set_voltage_limit(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_set_voltage_limit(payload)

    def _on_manual_smu_output_on(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_output_on()

    def _on_manual_smu_output_off(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_output_off()

    def _on_manual_smu_measure_voltage(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_measure_voltage()

    def _on_manual_smu_measure_current(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.smu_measure_current()

    def _on_manual_oscilloscope_autoscale(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_autoscale()

    def _on_manual_oscilloscope_run(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_run()

    def _on_manual_oscilloscope_stop(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_stop()

    def _on_manual_oscilloscope_single(self) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_single()

    def _on_manual_oscilloscope_measure_frequency(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_measure_frequency(payload)

    def _on_manual_oscilloscope_measure_vpp(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_measure_vpp(payload)

    def _on_manual_oscilloscope_measure_vrms(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_measure_vrms(payload)

    def _on_manual_oscilloscope_measure_mean(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_measure_mean(payload)

    def _on_manual_oscilloscope_measure_offset(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.oscilloscope_measure_offset(payload)

    def _on_manual_function_generator_apply(self, payload: dict[str, object]) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.function_generator_apply_config(payload)

    def _on_manual_function_generator_output_on(self, payload: dict[str, object] | None = None) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.function_generator_output_on(payload)

    def _on_manual_function_generator_output_off(self, payload: dict[str, object] | None = None) -> None:
        if self.manual_presenter is None:
            return
        self.manual_presenter.function_generator_output_off(payload)

    def _get_automation_context(self) -> dict[str, object]:
        return {
            "session": self.current_session,
            "instrument": self.current_instrument,
            "resource_name": self.current_resource,
            "instrument_type": self.current_type,
            "idn": self.current_idn,
        }

    def _on_automation_result(self, message: str) -> None:
        self.instrument_view.set_status(message)
        self.logger.info(message)

    def _on_automation_error(self, message: str) -> None:
        self.instrument_view.set_status(message)
        self.logger.error(message)
        messagebox.showerror("Automatización", message)

    def _on_manual_result(self, message: str) -> None:
        self.instrument_view.set_status(message)
        self.logger.info(message)

    def _on_manual_error(self, message: str) -> None:
        self.instrument_view.set_status(message)
        self.logger.error(message)
        messagebox.showerror("Control manual", message)
