"""Punto de entrada principal de la aplicación TFG VISA Platform."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path

from core.config_manager import ConfigManager
from core.logger import setup_logging
from gui.main_window import MainWindow


def main() -> None:
    project_root = Path(__file__).resolve().parent
    config_path = project_root / "config" / "instruments.json"

    config_manager = ConfigManager(config_path)
    config = config_manager.load()

    log_file = project_root / "logs" / "application.log"
    logger = setup_logging(log_file=log_file, level=config.get("log_level", "INFO"))

    root = tk.Tk()
    root.title("TFG VISA Platform")
    root.geometry("1100x700")

    MainWindow(root=root, config_manager=config_manager, logger=logger)
    root.mainloop()


if __name__ == "__main__":
    main()
