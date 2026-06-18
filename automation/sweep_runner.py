"""Runner de secuencias de barrido y adquisición periódica."""

from __future__ import annotations

import logging
from pathlib import Path

from data.csv_logger import CsvPathBuilder

from .sequences import (
    FrequencySweepConfig,
    FrequencySweepSequence,
    FunctionGeneratorAutomationPort,
    MultimeterAutomationPort,
    OscilloscopeAutomationPort,
    OscilloscopeMeasurementConfig,
    OscilloscopeMeasurementSequence,
    PeriodicMeasurementConfig,
    PeriodicMeasurementSequence,
    PowerSupplyAutomationPort,
    SmuAutomationPort,
    SmuVoltageSweepConfig,
    SmuVoltageSweepSequence,
    VoltageSweepConfig,
    VoltageSweepSequence,
)


class SweepRunner:
    """Punto de entrada sencillo para automatizaciones monoinstrumento.

    Diseñado para ser invocado desde GUI/controlador sin acoplarse a hardware real.
    """

    def __init__(self, logger: logging.Logger, output_dir: Path):
        self.logger = logger
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.path_builder = CsvPathBuilder(self.output_dir)
        self.last_output_path: Path | None = None

    def run_voltage_sweep(
        self,
        instrument: PowerSupplyAutomationPort,
        config: VoltageSweepConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        csv_path = self.path_builder.build(
            relative_dir="power_supply/voltage_sweep",
            filename_prefix="voltage_sweep",
            filename=csv_filename,
        )
        self.last_output_path = csv_path
        sequence = VoltageSweepSequence(
            instrument=instrument,
            config=config,
            logger=self.logger,
            csv_path=csv_path,
        )
        return sequence.run()

    def run_periodic_measurement(
        self,
        instrument: MultimeterAutomationPort,
        config: PeriodicMeasurementConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        csv_path = self.path_builder.build(
            relative_dir="multimeter/periodic_measurement",
            filename_prefix="periodic_measurement",
            filename=csv_filename,
        )
        self.last_output_path = csv_path
        sequence = PeriodicMeasurementSequence(
            instrument=instrument,
            config=config,
            logger=self.logger,
            csv_path=csv_path,
        )
        return sequence.run()

    def run_frequency_sweep(
        self,
        instrument: FunctionGeneratorAutomationPort,
        config: FrequencySweepConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        csv_path = self.path_builder.build(
            relative_dir="function_generator/frequency_sweep",
            filename_prefix="frequency_sweep",
            filename=csv_filename,
        )
        self.last_output_path = csv_path
        sequence = FrequencySweepSequence(
            instrument=instrument,
            config=config,
            logger=self.logger,
            csv_path=csv_path,
        )
        return sequence.run()

    def run_smu_voltage_sweep(
        self,
        instrument: SmuAutomationPort,
        config: SmuVoltageSweepConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        csv_path = self.path_builder.build(
            relative_dir="smu/voltage_sweep",
            filename_prefix="smu_voltage_sweep",
            filename=csv_filename,
        )
        self.last_output_path = csv_path
        sequence = SmuVoltageSweepSequence(
            instrument=instrument,
            config=config,
            logger=self.logger,
            csv_path=csv_path,
        )
        return sequence.run()

    def run_oscilloscope_measurement(
        self,
        instrument: OscilloscopeAutomationPort,
        config: OscilloscopeMeasurementConfig,
        csv_filename: str | None = None,
    ) -> list[dict[str, object]]:
        csv_path = self.path_builder.build(
            relative_dir="oscilloscope/periodic_measurement",
            filename_prefix="oscilloscope_measurement",
            filename=csv_filename,
        )
        self.last_output_path = csv_path
        sequence = OscilloscopeMeasurementSequence(
            instrument=instrument,
            config=config,
            logger=self.logger,
            csv_path=csv_path,
        )
        return sequence.run()
