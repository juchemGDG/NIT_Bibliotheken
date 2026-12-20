import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


class FakePin:
    def __init__(self, pin):
        self.pin = pin


class FakePWM:
    def __init__(self, pin):
        self.pin = pin

    def freq(self, frequency):
        self.frequency = frequency

    def duty_u16(self, value):
        self.duty_value = value

    def deinit(self):
        pass


machine = types.ModuleType("machine")
machine.Pin = FakePin
machine.PWM = FakePWM
spec = importlib.util.spec_from_file_location(
    "nitbw_niton_test", Path(__file__).with_name("nitbw_niton.py")
)
niton = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"machine": machine}):
    spec.loader.exec_module(niton)


class NitonBpmTest(unittest.TestCase):
    def setUp(self):
        self.ton = niton.NITon(15, geschwindigkeit=80)

    def test_set_bpm_alias(self):
        self.ton.set_bpm(140)
        self.assertEqual(self.ton.get_bpm(), 140)
        self.assertEqual(self.ton.getGeschw(), 140)

    def test_set_bpm_verwendet_gueltigkeitsgrenzen(self):
        self.ton.set_bpm(500)
        self.assertEqual(self.ton.get_bpm(), 100)


if __name__ == "__main__":
    unittest.main()
