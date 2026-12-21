import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


class FakePWM:
    def __init__(self, pin):
        self.duty_value = 0

    def freq(self, frequency):
        self.frequency = frequency

    def duty_u16(self, value):
        self.duty_value = value


machine = types.ModuleType("machine")
machine.PWM = FakePWM
spec = importlib.util.spec_from_file_location(
    "nitbw_toene_test", Path(__file__).with_name("nitbw_toene.py")
)
toene = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"machine": machine}):
    spec.loader.exec_module(toene)


class TempoTest(unittest.TestCase):
    def setUp(self):
        self.speaker = toene.TOENE(15, geschwindigkeit=60)
        self.phases = []
        self.sleep_patch = patch.object(
            toene, "sleep",
            side_effect=lambda duration: self.phases.append(
                (duration, self.speaker._pwm.duty_value)
            ),
        )
        self.sleep_patch.start()
        self.addCleanup(self.sleep_patch.stop)

    def test_notenlaengen_und_trennpause(self):
        for duration, expected in ((1 / 8, 0.5), (1 / 4, 1), (1 / 2, 2), (1, 4)):
            with self.subTest(duration=duration):
                self.phases.clear()
                self.speaker.ton(("C4", duration))
                self.assertAlmostEqual(sum(phase[0] for phase in self.phases), expected)
                self.assertAlmostEqual(self.phases[-1][0], 0.01)
                self.assertEqual(self.phases[0][1], 32768)
                self.assertEqual(self.phases[-1][1], 0)

    def test_tempo_aendern_und_pause(self):
        self.speaker.set_geschwindigkeit(120)
        self.speaker.spiele_lied([("C4", 1 / 4), ("P", 1 / 4)])
        self.assertAlmostEqual(sum(phase[0] for phase in self.phases), 1)
        self.assertAlmostEqual(self.phases[-1][0], 0.5)
        self.assertEqual(self.phases[-1][1], 0)
        self.assertEqual(self.speaker.get_geschwindigkeit(), 120)

    def test_set_bpm_alias(self):
        self.speaker.set_bpm(128)
        self.assertEqual(self.speaker.get_geschwindigkeit(), 128)

    def test_bpm_konstruktoralias(self):
        speaker = toene.TOENE(15, bpm=120)
        self.assertEqual(speaker.get_geschwindigkeit(), 120)

    def test_bpm_konstruktoralias_hat_vorrang(self):
        speaker = toene.TOENE(15, geschwindigkeit=80, bpm=120)
        self.assertEqual(speaker.get_geschwindigkeit(), 120)

    def test_set_bpm_verwendet_geschwindigkeit_gueltigkeitsgrenze(self):
        self.speaker.set_bpm(301)
        self.assertEqual(self.speaker.get_geschwindigkeit(), 60)

    def test_get_bpm_alias(self):
        self.speaker.set_bpm(128)
        self.assertEqual(self.speaker.get_bpm(), 128)
        self.assertEqual(self.speaker.get_bpm(), self.speaker.get_geschwindigkeit())

    def test_konstruktor_prueft_gueltigkeitsgrenze(self):
        for kwargs in ({"bpm": 500}, {"bpm": 19}, {"geschwindigkeit": 500},
                       {"geschwindigkeit": 10}):
            with self.subTest(**kwargs):
                speaker = toene.TOENE(15, **kwargs)
                self.assertEqual(speaker.get_bpm(), 60)

    def test_konstruktor_akzeptiert_grenzwerte(self):
        for bpm in (20, 300):
            with self.subTest(bpm=bpm):
                self.assertEqual(toene.TOENE(15, bpm=bpm).get_bpm(), bpm)

    def test_kurze_note_nicht_durch_trennpause_verlaengern(self):
        self.speaker.tone(("C4", 1 / 1000))
        self.assertAlmostEqual(sum(phase[0] for phase in self.phases), 0.004)
        self.assertTrue(all(phase[0] >= 0 for phase in self.phases))
        self.assertGreater(self.phases[0][0], 0)
        self.assertEqual(self.speaker._pwm.duty_value, 0)


if __name__ == "__main__":
    unittest.main()
