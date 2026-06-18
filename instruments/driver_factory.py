"""Resolución de drivers concretos a partir del IDN del instrumento."""

from __future__ import annotations

import logging
from typing import Any

from .base_instrument import BaseInstrument
from .keithley_2280s import Keithley2280SPowerSupply
from .keithley_2450_smu import Keithley2450SMU
from .keysight_2000x_oscilloscope import Keysight2000XOscilloscope
from .keysight_33500b_function_generator import Keysight33500BFunctionGenerator


class InstrumentDriverFactory:
    """Crea drivers concretos cuando el instrumento está soportado."""

    @staticmethod
    def create_from_idn(session: Any, resource_name: str, idn: str, logger: logging.Logger) -> BaseInstrument | None:
        normalized = (idn or "").strip().lower()

        if "keithley" in normalized and any(token in normalized for token in Keithley2280SPowerSupply.MODEL_TOKENS):
            logger.info("Driver resuelto: Keithley2280SPowerSupply para %s", resource_name)
            return Keithley2280SPowerSupply(
                session=session,
                resource_name=resource_name,
                idn=idn,
                logger=logger,
            )

        if "keithley" in normalized and "2450" in normalized:
            logger.info("Driver resuelto: Keithley2450SMU para %s", resource_name)
            return Keithley2450SMU(
                session=session,
                resource_name=resource_name,
                idn=idn,
                logger=logger,
            )

        if any(vendor in normalized for vendor in ("keysight", "agilent")) and any(
            hint in normalized for hint in Keysight2000XOscilloscope.MODEL_HINTS
        ):
            logger.info("Driver resuelto: Keysight2000XOscilloscope para %s", resource_name)
            return Keysight2000XOscilloscope(
                session=session,
                resource_name=resource_name,
                idn=idn,
                logger=logger,
            )

        if any(vendor in normalized for vendor in ("keysight", "agilent")) and "335" in normalized:
            logger.info("Driver resuelto: Keysight33500BFunctionGenerator para %s", resource_name)
            return Keysight33500BFunctionGenerator(
                session=session,
                resource_name=resource_name,
                idn=idn,
                logger=logger,
            )

        logger.info("No hay driver concreto para %s | IDN=%s", resource_name, idn)
        return None
