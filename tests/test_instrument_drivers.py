from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.utils import classify_instrument_type
from instruments.driver_factory import InstrumentDriverFactory
from instruments.keithley_2280s import Keithley2280SPowerSupply
from instruments.keithley_2450_smu import Keithley2450SMU
from instruments.keysight_33500b_function_generator import Keysight33500BFunctionGenerator
from instruments.keysight_2000x_oscilloscope import Keysight2000XOscilloscope

class FakeVisaSession:
    def __init__(self) -> None:
        self.writes: list[str] = []
        self.queries: list[str] = []
        self.responses = {
            "*IDN?": "KEITHLEY INSTRUMENTS,2280S-60-3,1234567,1.0.0",
            "MEAS:VOLT?": "12.34",
            "MEAS:CURR?": "0.56",
        }

    def write(self, command: str) -> None:
        self.writes.append(command)

    def query(self, command: str) -> str:
        self.queries.append(command)
        return self.responses[command]

    def close(self) -> None:
        return None


class Fake2450VisaSession:
    def __init__(self) -> None:
        self.writes: list[str] = []
        self.responses = {
            "*IDN?": "KEITHLEY INSTRUMENTS,MODEL 2450,01234567,1.7.3",
            "MEAS:VOLT?": "1.234",
            "MEAS:CURR?": "0.00056",
        }

    def write(self, command: str) -> None:
        self.writes.append(command)

    def query(self, command: str) -> str:
        return self.responses[command]

    def close(self) -> None:
        return None


class FakeScopeVisaSession:
    def __init__(self) -> None:
        self.writes: list[str] = []
        self.queries: list[str] = []
        self.responses = {
            "*IDN?": "KEYSIGHT TECHNOLOGIES,DSOX2014A,MY12345678,02.41.2015102200",
            ":MEASure:FREQuency?": "1000",
            ":MEASure:VPP?": "2.5",
            ":MEASure:VRMS?": "0.707",
            ":MEASure:VAVerage?": "0.12",
            ":MEASure:VTOP?": "1.10",
            ":MEASure:VBASe?": "-0.90",
            ":SYSTem:ERRor?": "+0,No error",
        }

    def write(self, command: str) -> None:
        self.writes.append(command)

    def query(self, command: str) -> str:
        self.queries.append(command)
        return self.responses[command]

    def close(self) -> None:
        return None


class FakeGeneratorVisaSession:
    def __init__(self) -> None:
        self.writes: list[str] = []
        self.responses = {
            "*IDN?": "KEYSIGHT TECHNOLOGIES,33500B,MY12345678,3.03-1.19-2.00-52-00",
        }

    def write(self, command: str) -> None:
        self.writes.append(command)

    def query(self, command: str) -> str:
        return self.responses[command]

    def close(self) -> None:
        return None


class TestInstrumentDrivers(unittest.TestCase):
    def setUp(self) -> None:
        self.logger = logging.getLogger("test_instrument_drivers")

    def test_classify_keithley_2280s_as_power_supply(self) -> None:
        idn = "KEITHLEY INSTRUMENTS,2280S-60-3,1234567,1.0.0"
        self.assertEqual(classify_instrument_type(idn), "power_supply")

    def test_driver_factory_resolves_keithley_2280s(self) -> None:
        session = FakeVisaSession()
        driver = InstrumentDriverFactory.create_from_idn(
            session=session,
            resource_name="USB0::TEST::INSTR",
            idn="KEITHLEY INSTRUMENTS,2280S-60-3,1234567,1.0.0",
            logger=self.logger,
        )
        self.assertIsInstance(driver, Keithley2280SPowerSupply)

    def test_keithley_2280s_driver_commands(self) -> None:
        session = FakeVisaSession()
        driver = Keithley2280SPowerSupply(
            session=session,
            resource_name="USB0::TEST::INSTR",
            idn="KEITHLEY INSTRUMENTS,2280S-60-3,1234567,1.0.0",
            logger=self.logger,
        )

        self.assertEqual(driver.identify(), "KEITHLEY INSTRUMENTS,2280S-60-3,1234567,1.0.0")
        driver.set_voltage(5.0)
        driver.set_current_limit(1.2)
        driver.output_on()
        driver.output_off()

        self.assertEqual(driver.measure_voltage(), 12.34)
        self.assertEqual(driver.measure_current(), 0.56)
        self.assertEqual(
            session.writes,
            ["VOLT 5.0", "CURR 1.2", "OUTP ON", "OUTP OFF"],
        )

    def test_keithley_2280s_parses_compound_measurement_response(self) -> None:
        session = FakeVisaSession()
        session.responses["MEAS:VOLT?"] = "+1.000000E-01A,+9.996445E-01V,+1.229552E+03s"
        session.responses["MEAS:CURR?"] = "+1.001836E-03A,+1.000000E+00V,+2.886597E+02s"
        driver = Keithley2280SPowerSupply(
            session=session,
            resource_name="USB0::TEST::INSTR",
            idn="KEITHLEY INSTRUMENTS,2280S-60-3,1234567,1.0.0",
            logger=self.logger,
        )

        self.assertAlmostEqual(driver.measure_voltage(), 0.9996445)
        self.assertAlmostEqual(driver.measure_current(), 0.001001836)

    def test_classify_keithley_2450_as_smu(self) -> None:
        idn = "KEITHLEY INSTRUMENTS,MODEL 2450,01234567,1.7.3"
        self.assertEqual(classify_instrument_type(idn), "smu")

    def test_driver_factory_resolves_keithley_2450(self) -> None:
        session = Fake2450VisaSession()
        driver = InstrumentDriverFactory.create_from_idn(
            session=session,
            resource_name="USB0::2450::INSTR",
            idn="KEITHLEY INSTRUMENTS,MODEL 2450,01234567,1.7.3",
            logger=self.logger,
        )
        self.assertIsInstance(driver, Keithley2450SMU)

    def test_keithley_2450_driver_commands(self) -> None:
        session = Fake2450VisaSession()
        driver = Keithley2450SMU(
            session=session,
            resource_name="USB0::2450::INSTR",
            idn="KEITHLEY INSTRUMENTS,MODEL 2450,01234567,1.7.3",
            logger=self.logger,
        )

        driver.set_source_voltage(2.0)
        driver.set_source_current(0.001)
        driver.set_current_limit(0.01)
        driver.set_voltage_limit(20.0)
        driver.output_on()
        driver.output_off()

        self.assertEqual(driver.measure_voltage(), 1.234)
        self.assertEqual(driver.measure_current(), 0.00056)
        self.assertEqual(
            session.writes,
            [
                "SOUR:FUNC VOLT",
                "SOUR:VOLT 2.0",
                "SOUR:FUNC CURR",
                "SOUR:CURR 0.001",
                "SENS:CURR:PROT 0.01",
                "SENS:VOLT:PROT 20.0",
                "OUTP ON",
                "OUTP OFF",
            ],
        )

    def test_classify_keysight_2000x_as_oscilloscope(self) -> None:
        idn = "KEYSIGHT TECHNOLOGIES,DSOX2014A,MY12345678,02.41.2015102200"
        self.assertEqual(classify_instrument_type(idn), "oscilloscope")

    def test_driver_factory_resolves_keysight_2000x(self) -> None:
        session = FakeScopeVisaSession()
        driver = InstrumentDriverFactory.create_from_idn(
            session=session,
            resource_name="USB0::SCOPE::INSTR",
            idn="KEYSIGHT TECHNOLOGIES,DSOX2014A,MY12345678,02.41.2015102200",
            logger=self.logger,
        )
        self.assertIsInstance(driver, Keysight2000XOscilloscope)

    def test_keysight_2000x_driver_commands(self) -> None:
        session = FakeScopeVisaSession()
        driver = Keysight2000XOscilloscope(
            session=session,
            resource_name="USB0::SCOPE::INSTR",
            idn="KEYSIGHT TECHNOLOGIES,DSOX2014A,MY12345678,02.41.2015102200",
            logger=self.logger,
        )

        driver.autoscale()
        driver.run()
        driver.stop()
        driver.single()
        self.assertEqual(driver.measure_frequency(1), 1000.0)
        self.assertEqual(driver.measure_vpp(2), 2.5)
        self.assertEqual(driver.measure_vrms(3), 0.707)
        self.assertEqual(driver.measure_mean(4), 0.12)
        self.assertAlmostEqual(driver.measure_offset(1), 0.1)
        self.assertEqual(driver.get_error(), "+0,No error")
        self.assertIn(":AUToscale", session.writes)
        self.assertIn(":RUN", session.writes)
        self.assertIn(":STOP", session.writes)
        self.assertIn(":SINGle", session.writes)
        self.assertIn(":MEASure:SOURce CHANnel1", session.writes)
        self.assertIn(":MEASure:SOURce CHANnel2", session.writes)
        self.assertIn(":MEASure:SOURce CHANnel3", session.writes)
        self.assertIn(":MEASure:SOURce CHANnel4", session.writes)
        self.assertIn(":MEASure:VPP?", session.queries)
        self.assertIn(":MEASure:VRMS?", session.queries)
        self.assertIn(":MEASure:VAVerage?", session.queries)
        self.assertIn(":MEASure:VTOP?", session.queries)
        self.assertIn(":MEASure:VBASe?", session.queries)

    def test_classify_keysight_33500b_as_function_generator(self) -> None:
        idn = "KEYSIGHT TECHNOLOGIES,33500B,MY12345678,3.03-1.19-2.00-52-00"
        self.assertEqual(classify_instrument_type(idn), "function_generator")

    def test_driver_factory_resolves_keysight_33500b(self) -> None:
        session = FakeGeneratorVisaSession()
        driver = InstrumentDriverFactory.create_from_idn(
            session=session,
            resource_name="USB0::GEN::INSTR",
            idn="KEYSIGHT TECHNOLOGIES,33500B,MY12345678,3.03-1.19-2.00-52-00",
            logger=self.logger,
        )
        self.assertIsInstance(driver, Keysight33500BFunctionGenerator)

    def test_keysight_33500b_driver_commands(self) -> None:
        session = FakeGeneratorVisaSession()
        driver = Keysight33500BFunctionGenerator(
            session=session,
            resource_name="USB0::GEN::INSTR",
            idn="KEYSIGHT TECHNOLOGIES,33500B,MY12345678,3.03-1.19-2.00-52-00",
            logger=self.logger,
        )

        self.assertEqual(driver.identify(), "KEYSIGHT TECHNOLOGIES,33500B,MY12345678,3.03-1.19-2.00-52-00")
        driver.set_channel(2)
        driver.set_output_load("High-Z / INF")
        driver.set_waveform("SINE")
        driver.set_frequency(1000.0)
        driver.set_amplitude(2.0)
        driver.set_offset(0.1)
        driver.set_phase(90.0)
        driver.output_on()
        driver.output_off()

        self.assertEqual(
            session.writes,
            [
                "OUTP2:LOAD INF",
                "SOUR2:FUNC SIN",
                "SOUR2:FREQ 1000.0",
                "SOUR2:VOLT 2.0",
                "SOUR2:VOLT:OFFS 0.1",
                "SOUR2:PHAS 90.0",
                "OUTP2 ON",
                "OUTP2 OFF",
            ],
        )


if __name__ == "__main__":
    unittest.main()