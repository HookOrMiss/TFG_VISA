"""Panel base para automatizaciones futuras."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class AutomationPanel(ttk.LabelFrame):
    def __init__(self, parent: tk.Widget, on_placeholder_action: callable):
        super().__init__(parent, text="Automatización (base)")
        self.on_placeholder_action = on_placeholder_action

        ttk.Label(
            self,
            text="Stubs listos para futuras secuencias de barrido y control multinstrumento.",
        ).grid(row=0, column=0, columnspan=2, padx=8, pady=8, sticky="w")

        ttk.Button(
            self,
            text="Stub: Barrido de tensión",
            command=lambda: self.on_placeholder_action("voltage_sweep"),
        ).grid(row=1, column=0, padx=8, pady=8, sticky="ew")

        ttk.Button(
            self,
            text="Stub: Barrido de frecuencia",
            command=lambda: self.on_placeholder_action("frequency_sweep"),
        ).grid(row=1, column=1, padx=8, pady=8, sticky="ew")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
