from __future__ import annotations

import csv
import logging
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from automation.sequences import (
    AutomationSequence,
    FrequencySweepConfig,
    FrequencySweepSequence,
    PeriodicMeasurementConfig,
    PeriodicMeasurementSequence,
    SequenceExecutionError,
    SequenceStep,
    VoltageSweepConfig,
    VoltageSweepSequence,
)
from automation.sweep_runner import SweepRunner


class MockPowerSupply:
    def __init__(self) -> None:
        self.output_enabled = False
        self.voltage = 0.0

    def set_voltage(self, volts: float) -> None:
        self.voltage = volts

    def output_on(self) -> None:
        self.output_enabled = True

    def output_off(self) -> None:
        self.output_enabled = False

    def measure_voltage(self) -> float:
        return self.voltage

    def measure_current(self) -> float:
        return self.voltage / 10.0


class MockPowerSupplyNoMeasurements(MockPowerSupply):
    def measure_voltage(self) -> float:
        raise NotImplementedError

    def measure_current(self) -> float:
        raise NotImplementedError


class MockMultimeter:
    def __init__(self) -> None:
        self._v = 1.0
        self._i = 0.1
        self._r = 100.0

    def measure_voltage_dc(self) -> float:
        self._v += 0.5
        return self._v

    def measure_current_dc(self) -> float:
        self._i += 0.05
        return self._i

    def measure_resistance(self) -> float:
        self._r += 5.0
        return self._r


class MockFunctionGenerator:
    def __init__(self) -> None:
        self.channel = 1
        self.waveform = "SINE"
        self.frequency = 0.0
        self.amplitude = 0.0
        self.offset = 0.0
        self.output_enabled = False

    def set_channel(self, channel: int) -> None:
        self.channel = int(channel)

    def set_waveform(self, waveform: str) -> None:
        self.waveform = waveform

    def set_frequency(self, hz: float) -> None:
        self.frequency = hz

    def set_amplitude(self, volts: float) -> None:
        self.amplitude = volts

    def set_offset(self, volts: float) -> None:
        self.offset = volts

    def output_on(self) -> None:
        self.output_enabled = True

    def output_off(self) -> None:
        self.output_enabled = False


class TestSequences(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("test_sequences")

    def test_add_step(self) -> None:
        seq = AutomationSequence(name="test")
        seq.add_step(SequenceStep(name="step1", action="noop"))
        self.assertEqual(len(seq.steps), 1)
        self.assertEqual(seq.steps[0].name, "step1")

    def test_voltage_sweep_sequence_generates_rows_and_csv(self) -> None:
        instrument = MockPowerSupply()
        config = VoltageSweepConfig(start_voltage=0.0, end_voltage=1.0, step_voltage=0.5, wait_s=0.0)

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "voltage.csv"
            seq = VoltageSweepSequence(instrument=instrument, config=config, logger=self.logger, csv_path=csv_path)
            rows = seq.run()

            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[0]["set_voltage"], 0.0)
            self.assertEqual(rows[-1]["set_voltage"], 1.0)
            self.assertEqual(rows[-1]["measured_current"], 0.1)
            self.assertFalse(instrument.output_enabled)

            with csv_path.open("r", encoding="utf-8-sig") as f:
                exported = list(csv.DictReader(f))
            self.assertEqual(len(exported), 3)
            self.assertEqual(
                list(exported[0].keys()),
                ["step", "timestamp", "elapsed_time_s", "set_voltage", "measured_voltage", "measured_current"],
            )

    def test_voltage_sweep_optional_measurements_as_none(self) -> None:
        instrument = MockPowerSupplyNoMeasurements()
        config = VoltageSweepConfig(start_voltage=0.0, end_voltage=0.0, step_voltage=1.0, wait_s=0.0)
        seq = VoltageSweepSequence(instrument=instrument, config=config, logger=self.logger)
        rows = seq.run()
        self.assertEqual(rows[0]["measured_voltage"], None)
        self.assertEqual(rows[0]["measured_current"], None)

    def test_periodic_measurement_num_samples(self) -> None:
        instrument = MockMultimeter()
        config = PeriodicMeasurementConfig(mode="voltage_dc", interval_s=0.0, num_samples=4)
        seq = PeriodicMeasurementSequence(instrument=instrument, config=config, logger=self.logger)
        rows = seq.run()

        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["mode"], "voltage_dc")
        self.assertGreater(rows[-1]["value"], rows[0]["value"])

    def test_periodic_measurement_requires_limit(self) -> None:
        instrument = MockMultimeter()
        config = PeriodicMeasurementConfig(mode="resistance", interval_s=0.0)
        seq = PeriodicMeasurementSequence(instrument=instrument, config=config, logger=self.logger)
        with self.assertRaises(SequenceExecutionError):
            seq.run()

    def test_frequency_sweep_sequence_generates_rows(self) -> None:
        instrument = MockFunctionGenerator()
        config = FrequencySweepConfig(
            channel=2,
            waveform="SINE",
            start_frequency=100.0,
            end_frequency=300.0,
            step_frequency=100.0,
            amplitude=2.0,
            offset=0.2,
            wait_s=0.0,
        )
        seq = FrequencySweepSequence(instrument=instrument, config=config, logger=self.logger)
        rows = seq.run()

        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["set_frequency"], 100.0)
        self.assertEqual(rows[-1]["set_frequency"], 300.0)
        self.assertEqual(rows[0]["set_amplitude"], 2.0)
        self.assertEqual(instrument.channel, 2)
        self.assertFalse(instrument.output_enabled)

    def test_periodic_measurement_csv_headers(self) -> None:
        instrument = MockMultimeter()
        config = PeriodicMeasurementConfig(mode="current_dc", interval_s=0.0, num_samples=2)

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "periodic.csv"
            seq = PeriodicMeasurementSequence(instrument=instrument, config=config, logger=self.logger, csv_path=csv_path)
            seq.run()

            with csv_path.open("r", encoding="utf-8-sig") as f:
                exported = list(csv.DictReader(f))

            self.assertEqual(len(exported), 2)
            self.assertEqual(list(exported[0].keys()), ["sample", "timestamp", "mode", "value"])

    def test_sweep_runner_exports_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = SweepRunner(logger=self.logger, output_dir=Path(tmp))

            ps_rows = runner.run_voltage_sweep(
                instrument=MockPowerSupply(),
                config=VoltageSweepConfig(0.0, 1.0, 1.0, wait_s=0.0),
                csv_filename="ps_custom.csv",
            )
            fg_rows = runner.run_frequency_sweep(
                instrument=MockFunctionGenerator(),
                config=FrequencySweepConfig(
                    channel=1,
                    waveform="SQUARE",
                    start_frequency=10.0,
                    end_frequency=20.0,
                    step_frequency=10.0,
                    amplitude=1.0,
                    offset=0.0,
                    wait_s=0.0,
                ),
                csv_filename="fg_custom.csv",
            )
            dmm_rows = runner.run_periodic_measurement(
                instrument=MockMultimeter(),
                config=PeriodicMeasurementConfig(mode="current_dc", interval_s=0.0, num_samples=2),
                csv_filename="dmm_custom.csv",
            )

            self.assertEqual(len(ps_rows), 2)
            self.assertEqual(len(fg_rows), 2)
            self.assertEqual(len(dmm_rows), 2)
            self.assertTrue((Path(tmp) / "power_supply" / "voltage_sweep" / "ps_custom.csv").exists())
            self.assertTrue((Path(tmp) / "function_generator" / "frequency_sweep" / "fg_custom.csv").exists())
            self.assertTrue((Path(tmp) / "multimeter" / "periodic_measurement" / "dmm_custom.csv").exists())

    def test_sweep_runner_default_naming_and_subfolders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = SweepRunner(logger=self.logger, output_dir=Path(tmp))
            runner.run_voltage_sweep(
                instrument=MockPowerSupply(),
                config=VoltageSweepConfig(0.0, 0.0, 1.0, wait_s=0.0),
            )

            generated = list((Path(tmp) / "power_supply" / "voltage_sweep").glob("voltage_sweep_*.csv"))
            self.assertEqual(len(generated), 1)
            self.assertEqual(runner.last_output_path, generated[0])


if __name__ == "__main__":
    unittest.main()
