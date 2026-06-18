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

from automation.sequences import OscilloscopeMeasurementConfig, OscilloscopeMeasurementSequence


class MockOscilloscope:
    def __init__(self) -> None:
        self.frequency_calls = 0
        self.sample_voltage = 0.0

    def measure_frequency(self, channel: int = 1) -> float:
        self.frequency_calls += 1
        return 1000.0 * channel

    def measure_vpp(self, channel: int = 1) -> float:
        return 2.0 * channel

    def measure_vrms(self, channel: int = 1) -> float:
        return 0.707 * channel

    def measure_mean(self, channel: int = 1) -> float:
        return 0.1 * channel

    def measure_offset(self, channel: int = 1) -> float:
        return 0.1 * channel

    def measure_voltage_sample(self, channel: int = 1) -> float:
        self.sample_voltage += 0.1
        return self.sample_voltage * channel

    def acquire_voltage_samples(self, channel: int = 1, num_samples: int = 100) -> list[float]:
        return [channel * 0.1 * index for index in range(1, num_samples + 1)]


class TestOscilloscopeSequences(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("test_oscilloscope_sequences")

    def test_oscilloscope_measurement_sequence_generates_csv(self) -> None:
        instrument = MockOscilloscope()
        config = OscilloscopeMeasurementConfig(channel=2, acquisition_mode="manual", interval_s=0.0, num_samples=3)

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "osc.csv"
            seq = OscilloscopeMeasurementSequence(instrument=instrument, config=config, logger=self.logger, csv_path=csv_path)
            rows = seq.run()

            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["row_type"], "summary")
            self.assertEqual(rows[0]["channel"], 2)
            self.assertEqual(rows[0]["acquisition_mode"], "manual")
            self.assertEqual(rows[0]["interval_s"], 0.0)
            self.assertEqual(rows[0]["frequency_hz"], 2000.0)
            self.assertEqual(rows[0]["vpp_v"], 4.0)
            self.assertEqual(rows[0]["voltage_v"], None)
            self.assertEqual(rows[1]["row_type"], "sample")
            self.assertEqual(rows[1]["frequency_hz"], None)
            self.assertAlmostEqual(rows[1]["voltage_v"], 0.2)

            with csv_path.open("r", encoding="utf-8-sig") as f:
                exported = list(csv.DictReader(f))

            self.assertEqual(
                list(exported[0].keys()),
                [
                    "row_type",
                    "sample",
                    "timestamp",
                    "channel",
                    "acquisition_mode",
                    "interval_s",
                    "frequency_hz",
                    "vpp_v",
                    "vrms_v",
                    "offset_v",
                    "mean_v",
                    "voltage_v",
                ],
            )

    def test_oscilloscope_auto_interval_uses_measured_frequency(self) -> None:
        instrument = MockOscilloscope()
        config = OscilloscopeMeasurementConfig(channel=2, acquisition_mode="auto", num_samples=10)
        seq = OscilloscopeMeasurementSequence(instrument=instrument, config=config, logger=self.logger)

        rows = seq.run()

        self.assertEqual(len(rows), 11)
        self.assertEqual(rows[0]["acquisition_mode"], "auto")
        self.assertAlmostEqual(rows[0]["interval_s"], 1.0 / (2000.0 * 10.0))
        self.assertEqual(rows[0]["row_type"], "summary")
        self.assertEqual(rows[1]["row_type"], "sample")
        self.assertIsNone(rows[1]["vpp_v"])
        self.assertIsNotNone(rows[1]["voltage_v"])


if __name__ == "__main__":
    unittest.main()