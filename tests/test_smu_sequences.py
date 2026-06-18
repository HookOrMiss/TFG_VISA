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

from automation.sequences import SmuVoltageSweepConfig, SmuVoltageSweepSequence


class MockSmu:
    def __init__(self) -> None:
        self.source_voltage = 0.0
        self.current_limit = 0.01
        self.output_enabled = False

    def set_source_voltage(self, volts: float) -> None:
        self.source_voltage = float(volts)

    def set_current_limit(self, amps: float) -> None:
        self.current_limit = float(amps)

    def output_on(self) -> None:
        self.output_enabled = True

    def output_off(self) -> None:
        self.output_enabled = False

    def measure_voltage(self) -> float:
        return self.source_voltage

    def measure_current(self) -> float:
        return min(self.current_limit, abs(self.source_voltage) / 1000.0)


class TestSmuSequences(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("test_smu_sequences")

    def test_smu_voltage_sweep_generates_csv_with_expected_columns(self) -> None:
        instrument = MockSmu()
        config = SmuVoltageSweepConfig(
            start_voltage=0.0,
            end_voltage=1.0,
            step_voltage=0.5,
            current_limit=0.01,
            wait_s=0.0,
        )

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "smu.csv"
            seq = SmuVoltageSweepSequence(instrument=instrument, config=config, logger=self.logger, csv_path=csv_path)
            rows = seq.run()

            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[-1]["set_voltage"], 1.0)

            with csv_path.open("r", encoding="utf-8-sig") as f:
                exported = list(csv.DictReader(f))

            self.assertEqual(
                list(exported[0].keys()),
                ["step", "timestamp", "set_voltage", "measured_voltage", "measured_current"],
            )


if __name__ == "__main__":
    unittest.main()