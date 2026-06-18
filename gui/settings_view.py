"""Vista de ajustes generales de la aplicación."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk


class SettingsView(ttk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        export_dir: str,
        timeout_ms: int,
        force_mock: bool,
        log_level: str,
        on_save: callable,
    ):
        super().__init__(parent, padding=(6, 6, 6, 2))
        self.on_save = on_save

        self.export_dir_var = tk.StringVar(value=export_dir)
        self.timeout_var = tk.StringVar(value=str(timeout_ms))
        self.force_mock_var = tk.BooleanVar(value=force_mock)
        self.log_level_var = tk.StringVar(value=log_level or "INFO")

        self._build_ui()

    def _build_ui(self) -> None:
        ttk.Label(self, text="Ajustes", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 6))
        ttk.Label(
            self,
            text="Define la carpeta de exportación, conexión VISA y nivel de detalle del log.",
            foreground="#56616d",
        ).pack(anchor="w", pady=(0, 8))

        ttk.Separator(self, orient="horizontal").pack(fill="x", pady=(0, 10))

        container = ttk.LabelFrame(self, text="Configuración general", style="Section.TLabelframe", padding=12)
        container.pack(fill="x")

        ttk.Label(container, text="Carpeta de exportación de datos:").grid(
            row=0,
            column=0,
            sticky="w",
            pady=6,
        )
        ttk.Entry(container, textvariable=self.export_dir_var).grid(row=0, column=1, sticky="ew", padx=(10, 8), pady=6)
        ttk.Button(container, text="Seleccionar", command=self._choose_folder).grid(row=0, column=2, pady=6, sticky="ew")

        ttk.Label(container, text="Timeout VISA (ms):").grid(row=1, column=0, sticky="w", pady=6)
        ttk.Entry(container, textvariable=self.timeout_var, width=12).grid(
            row=1,
            column=1,
            sticky="w",
            padx=(10, 8),
            pady=6,
        )

        ttk.Checkbutton(
            container,
            text="Forzar modo mock aunque exista VISA real",
            variable=self.force_mock_var,
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=6)

        ttk.Label(container, text="Nivel de log:").grid(row=3, column=0, sticky="w", pady=6)
        ttk.Combobox(
            container,
            textvariable=self.log_level_var,
            values=["DEBUG", "INFO", "WARNING", "ERROR"],
            state="readonly",
            width=12,
        ).grid(row=3, column=1, sticky="w", padx=(10, 8), pady=6)

        ttk.Separator(container, orient="horizontal").grid(row=4, column=0, columnspan=3, sticky="ew", pady=(10, 8))

        ttk.Button(container, text="Guardar ajustes", style="Primary.TButton", command=self._save).grid(
            row=5,
            column=2,
            sticky="e",
            pady=(2, 0),
        )

        container.grid_columnconfigure(1, weight=1)

    def _choose_folder(self) -> None:
        folder = filedialog.askdirectory()
        if folder:
            self.export_dir_var.set(str(Path(folder)))

    def _save(self) -> None:
        self.on_save(
            self.export_dir_var.get().strip(),
            self.timeout_var.get().strip(),
            self.force_mock_var.get(),
            self.log_level_var.get().strip(),
        )
