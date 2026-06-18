"""Clase base de instrumento SCPI genérico."""

from __future__ import annotations

from typing import Any


class BaseInstrument:
    def __init__(self, session: Any, resource_name: str, idn: str, instrument_type: str):
        self.session = session
        self.resource_name = resource_name
        self.idn = idn
        self.instrument_type = instrument_type

    def query(self, command: str) -> str:
        return str(self.session.query(command)).strip()

    def write(self, command: str) -> None:
        self.session.write(command)

    def identify(self) -> str:
        return self.query("*IDN?")

    def reset(self) -> None:
        self.write("*RST")

    def close(self) -> None:
        self.session.close()
