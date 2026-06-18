from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.utils import classify_instrument_type
from core.visa_manager import VisaManager


class TestMockInstruments(unittest.TestCase):
    def test_classification(self) -> None:
        self.assertEqual(classify_instrument_type("ACME,PSU-100,123,1.0"), "power_supply")
        self.assertEqual(classify_instrument_type("ACME,DMM-200,123,1.0"), "multimeter")
        self.assertEqual(classify_instrument_type("ACME,FG-300,123,1.0"), "function_generator")
        self.assertEqual(classify_instrument_type("ACME,DSO-400,123,1.0"), "oscilloscope")
        self.assertEqual(classify_instrument_type("ACME,GENERIC,123,1.0"), "unknown")

    def test_mock_visa_fallback(self) -> None:
        logger = logging.getLogger("test")
        vm = VisaManager(
            logger=logger,
            use_mock_when_no_visa=True,
            force_mock_backend=True,
            mock_resources={"USB0::MOCK::INSTR": "ACME,DMM-500,001,1.0"},
        )
        vm.resource_manager = None

        resources = vm.list_resources()
        self.assertIn("USB0::MOCK::INSTR", resources)

        inst = vm.connect("USB0::MOCK::INSTR")
        idn = vm.query(inst, "*IDN?")
        self.assertIn("DMM-500", idn)


if __name__ == "__main__":
    unittest.main()
