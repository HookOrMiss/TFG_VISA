"""Controlador de automatizaciones monoinstrumento.

Punto de integración natural con la GUI del panel de instrumento.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from .sequences import (
    AutomationSequence,
    FrequencySweepConfig,
    FunctionGeneratorAutomationPort,
    MultimeterAutomationPort,
    OscilloscopeAutomationPort,
    OscilloscopeMeasurementConfig,
    PeriodicMeasurementConfig,
    PowerSupplyAutomationPort,
    SmuAutomationPort,
    SmuVoltageSweepConfig,
    VoltageSweepConfig,
)
from .sweep_runner import SweepRunner


class ExperimentController:
    def __init__(self, logger: logging.Logger, output_dir: Path):
        self.logger = logger
        self.runner = SweepRunner(logger=logger, output_dir=output_dir)

    def execute_sequence(self, sequence: AutomationSequence, context: dict[str, Any] | None = None) -> None:
        """Compatibilidad con la definición declarativa inicial."""
        context = context or {}
        self.logger.info("Ejecutando secuencia declarativa '%s' con %d pasos", sequence.name, len(sequence.steps))
        for step in sequence.steps:
            self.logger.info("Paso: %s | Acción: %s | Params: %s", step.name, step.action, step.parameters)
        self.logger.info("Secuencia declarativa finalizada. Contexto: %s", context)

    def run_power_supply_voltage_sweep(
        self,
        instrument: PowerSupplyAutomationPort,
        config: VoltageSweepConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        return self.runner.run_voltage_sweep(instrument=instrument, config=config, csv_filename=csv_filename)

    def run_multimeter_periodic_measurement(
        self,
        instrument: MultimeterAutomationPort,
        config: PeriodicMeasurementConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        return self.runner.run_periodic_measurement(instrument=instrument, config=config, csv_filename=csv_filename)

    def run_function_generator_frequency_sweep(
        self,
        instrument: FunctionGeneratorAutomationPort,
        config: FrequencySweepConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        return self.runner.run_frequency_sweep(instrument=instrument, config=config, csv_filename=csv_filename)

    def run_smu_voltage_sweep(
        self,
        instrument: SmuAutomationPort,
        config: SmuVoltageSweepConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        return self.runner.run_smu_voltage_sweep(instrument=instrument, config=config, csv_filename=csv_filename)

    def run_oscilloscope_measurement(
        self,
        instrument: OscilloscopeAutomationPort,
        config: OscilloscopeMeasurementConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        return self.runner.run_oscilloscope_measurement(instrument=instrument, config=config, csv_filename=csv_filename)

    @staticmethod
    def build_config_from_payload(payload: dict[str, Any], config_cls: type[Any]) -> Any:
        """Ayuda simple para integrar formularios GUI en futuras iteraciones."""
        return config_cls(**payload)
