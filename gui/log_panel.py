"""Panel de logs para la GUI."""

from __future__ import annotations

import logging
import tkinter as tk
from tkinter import ttk


class TkTextHandler(logging.Handler):
    def __init__(self, text_widget: tk.Text):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record: logging.LogRecord) -> None:
        message = self.format(record)

        def append() -> None:
            self.text_widget.configure(state="normal")
            self.text_widget.insert("end", message + "\n")
            self.text_widget.see("end")
            self.text_widget.configure(state="disabled")

        self.text_widget.after(0, append)


class LogPanel(ttk.LabelFrame):
    def __init__(self, parent: tk.Widget, logger: logging.Logger):
        super().__init__(parent, text="Logs", padding=8)
        self.logger = logger

        self.text = tk.Text(self, height=16, state="disabled", wrap="word")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)

        self.text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Botón para expandir el panel de logs
        expand_btn = ttk.Button(self, text="Pantalla grande", command=self._expand_logs)
        expand_btn.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        gui_handler = TkTextHandler(self.text)
        gui_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%H:%M:%S")
        )
        self.logger.addHandler(gui_handler)

    def _expand_logs(self):
        win = tk.Toplevel(self)
        win.title("Logs - Pantalla grande")
        win.geometry("900x600")
        text = tk.Text(win, state="normal", wrap="word")
        text.pack(fill="both", expand=True)
        # Copiar el contenido actual del log
        text.insert("end", self.text.get("1.0", "end"))
        text.configure(state="disabled")
        # Scrollbar
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
