"""Gestión de configuración JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .exceptions import ConfigurationError


DEFAULT_CONFIG: dict[str, Any] = {
    "export_dir": "data/exports",
    "log_level": "INFO",
    "visa_timeout_ms": 3000,
    "use_mock_when_no_visa": False,
    "force_mock_backend": False,
    "mock_resources": {
        "USB0::0x1111::0x0001::PSU001::INSTR": "ACME,PSU-100,PSU001,1.0",
        "USB0::0x2222::0x0002::DMM001::INSTR": "ACME,DMM-500,DMM001,1.0",
    },
}


class ConfigManager:
    def __init__(self, config_path: Path):
        self.config_path = config_path

    def load(self) -> dict[str, Any]:
        if not self.config_path.exists():
            self.save(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()

        try:
            with self.config_path.open("r", encoding="utf-8") as f:
                data: dict[str, Any] = json.load(f)
        except Exception as exc:
            raise ConfigurationError(f"No se pudo cargar configuración: {exc}") from exc

        merged = DEFAULT_CONFIG.copy()
        merged.update(data)
        return merged

    def save(self, config: dict[str, Any]) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self.config_path.open("w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
        except Exception as exc:
            raise ConfigurationError(f"No se pudo guardar configuración: {exc}") from exc
