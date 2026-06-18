"""Vista Inicio: detección, selección y conexión de instrumentos."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class HomeView(ttk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        on_scan: callable,
        on_select_resource: callable,
        on_identify: callable,
        on_open_instrument: callable,
        on_open_dual_manual: callable,
    ):
        super().__init__(parent, padding=(6, 6, 6, 2))
        self.on_scan = on_scan
        self.on_select_resource = on_select_resource
        self.on_identify = on_identify
        self.on_open_instrument = on_open_instrument
        self.on_open_dual_manual = on_open_dual_manual

        self.selected_resource_var = tk.StringVar(value="-")
        self.connection_state_var = tk.StringVar(value="Desconectado")
        self.idn_var = tk.StringVar(value="-")
        self.type_var = tk.StringVar(value="-")

        self._build_ui()

    def _build_ui(self) -> None:
        header = ttk.Label(self, text="Inicio · Gestión de instrumentos VISA", font=("Segoe UI", 13, "bold"))
        header.pack(anchor="w", pady=(0, 6))

        help_text = (
            "Paso 1: Escanea dispositivos.\n"
            "Paso 2: Selecciona un recurso VISA.\n"
            "Paso 3: Identifica el instrumento y abre su control."
        )
        ttk.Label(self, text=help_text, foreground="#4f5964", justify="left").pack(anchor="w", pady=(0, 10))

        ttk.Separator(self, orient="horizontal").pack(fill="x", pady=(0, 10))

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = ttk.LabelFrame(body, text="Recursos detectados", style="Section.TLabelframe", padding=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)

        right = ttk.LabelFrame(body, text="Detalle del recurso seleccionado", style="Section.TLabelframe", padding=12)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(1, weight=1)

        ttk.Label(left, text="Escanea para detectar recursos disponibles en el backend VISA.", foreground="#5a6673").grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        self.scan_button = ttk.Button(left, text="Escanear dispositivos", style="Primary.TButton", command=self.on_scan)
        self.scan_button.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        list_frame = ttk.Frame(left)
        list_frame.grid(row=2, column=0, sticky="nsew")
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)

        self.resource_list = tk.Listbox(list_frame, height=14, borderwidth=1, relief="solid")
        self.resource_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.resource_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.resource_list.configure(yscrollcommand=scrollbar.set)
        self.resource_list.bind("<<ListboxSelect>>", self._on_select)

        details = [
            ("Dirección VISA", self.selected_resource_var),
            ("Estado de conexión", self.connection_state_var),
            ("Respuesta *IDN?", self.idn_var),
            ("Tipo inferido", self.type_var),
        ]
        for row, (label, var) in enumerate(details):
            ttk.Label(right, text=f"{label}:", font=("Segoe UI", 9, "bold")).grid(
                row=row, column=0, sticky="nw", pady=5
            )
            ttk.Label(right, textvariable=var, wraplength=360, justify="left").grid(
                row=row, column=1, sticky="nw", pady=5, padx=(10, 0)
            )

        ttk.Separator(right, orient="horizontal").grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 10))

        button_row = ttk.Frame(right)
        button_row.grid(row=5, column=0, columnspan=2, sticky="ew")
        button_row.grid_columnconfigure((0, 1, 2), weight=1)

        ttk.Button(button_row, text="Identificar", command=self._identify).grid(row=0, column=0, padx=4, sticky="ew")
        ttk.Button(button_row, text="Abrir instrumento", command=self.on_open_instrument).grid(
            row=0,
            column=1,
            padx=4,
            sticky="ew",
        )
        self.dual_button = ttk.Button(button_row, text="Control dual", command=self._open_dual, state="disabled")
        self.dual_button.grid(row=0, column=2, padx=4, sticky="ew")

    def set_resources(self, resources: list[str]) -> None:
        self.resource_list.delete(0, tk.END)
        for resource in resources:
            self.resource_list.insert(tk.END, resource)

        if not resources:
            self.selected_resource_var.set("-")
        self.dual_button.configure(state="normal" if len(resources) >= 2 else "disabled")

    def get_selected_resource(self) -> str | None:
        selected = self.resource_list.curselection()
        if not selected:
            return None
        return self.resource_list.get(selected[0])

    def set_resource_info(self, resource_name: str, status: str, idn: str, instrument_type: str) -> None:
        self.selected_resource_var.set(resource_name or "-")
        self.connection_state_var.set(status)
        self.idn_var.set(idn or "-")
        self.type_var.set(instrument_type or "-")

    def _on_select(self, _event: tk.Event) -> None:
        selected = self.get_selected_resource()
        self.selected_resource_var.set(selected or "-")
        if selected:
            self.on_select_resource(selected)

    def _identify(self) -> None:
        self.on_identify(self.get_selected_resource())

    def _open_dual(self) -> None:
        self.on_open_dual_manual(self.get_selected_resource())
