"""Gestión de recursos VISA reales y mock para desarrollo."""

from __future__ import annotations

import logging
from typing import Any

from .exceptions import VisaCommunicationError, VisaConnectionError

try:
    import pyvisa  # type: ignore
except Exception:  # pragma: no cover - se prueba vía fallback
    pyvisa = None


class MockVisaInstrument:
    def __init__(self, resource_name: str, idn: str):
        self.resource_name = resource_name
        self._idn = idn
        self.timeout = 3000

    def query(self, command: str) -> str:
        if command.strip().upper() == "*IDN?":
            return self._idn
        return "OK"

    def write(self, command: str) -> None:  # noqa: ARG002
        return None

    def close(self) -> None:
        return None


class MockVisaResourceManager:
    def __init__(self, resources: dict[str, str]):
        self.resources = resources

    def list_resources(self) -> tuple[str, ...]:
        return tuple(self.resources.keys())

    def open_resource(self, resource_name: str) -> MockVisaInstrument:
        if resource_name not in self.resources:
            raise VisaConnectionError(f"Recurso mock no encontrado: {resource_name}")
        return MockVisaInstrument(resource_name, self.resources[resource_name])


class VisaManager:
    def __init__(
        self,
        logger: logging.Logger,
        timeout_ms: int = 3000,
        use_mock_when_no_visa: bool = True,
        force_mock_backend: bool = False,
        mock_resources: dict[str, str] | None = None,
    ):
        self.logger = logger
        self.timeout_ms = timeout_ms
        self.use_mock_when_no_visa = use_mock_when_no_visa
        self.force_mock_backend = force_mock_backend
        self.mock_resources = mock_resources or {}
        self.resource_manager: Any | None = None
        self.is_mock_backend = False

    def initialize(self) -> None:
        if self.force_mock_backend:
            self.resource_manager = MockVisaResourceManager(self.mock_resources)
            self.is_mock_backend = True
            self.logger.info("Usando backend VISA mock por configuración explícita")
            return

        if pyvisa is not None:
            try:
                self.resource_manager = pyvisa.ResourceManager()
                self.is_mock_backend = False
                self.logger.info("Backend VISA real inicializado correctamente")
                return
            except Exception as exc:
                self.logger.warning("No se pudo inicializar backend VISA real: %s", exc)

        if self.use_mock_when_no_visa:
            self.resource_manager = MockVisaResourceManager(self.mock_resources)
            self.is_mock_backend = True
            self.logger.info("Usando backend VISA mock")
            return

        raise VisaConnectionError("No hay backend VISA disponible y el mock está desactivado")

    def list_resources(self) -> list[str]:
        if self.resource_manager is None:
            self.initialize()
        try:
            resources = self.resource_manager.list_resources()
            return list(resources)
        except Exception as exc:
            raise VisaConnectionError(f"Error listando recursos VISA: {exc}") from exc

    def connect(self, resource_name: str) -> Any:
        if self.resource_manager is None:
            self.initialize()
        try:
            instrument = self.resource_manager.open_resource(resource_name)
            instrument.timeout = self.timeout_ms
            return instrument
        except Exception as exc:
            raise VisaConnectionError(f"No se pudo conectar a {resource_name}: {exc}") from exc

    def query(self, instrument: Any, command: str) -> str:
        try:
            return str(instrument.query(command)).strip()
        except Exception as exc:
            raise VisaCommunicationError(f"Error en query '{command}': {exc}") from exc

    def close(self, instrument: Any | None) -> None:
        if instrument is None:
            return
        try:
            instrument.close()
        except Exception as exc:
            self.logger.warning("Error cerrando recurso: %s", exc)
