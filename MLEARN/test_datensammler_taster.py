"""
Host-Test (CPython) fuer nitbw_datensammler: Taster gegen GND und gegen 3,3 V.

Simuliert einen prellenden Taster und prueft, dass jeder Druck genau eine
Messung ausloest, und zwar erst nach dem Loslassen.

Aufruf im Ordner MLEARN:  python -m unittest test_datensammler_taster -v
"""

import contextlib
import importlib.util
import io
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


class FakeUhr:
    """Simulierte Zeit in Millisekunden, ersetzt time.sleep_ms."""

    def __init__(self):
        self.jetzt = 0

    def sleep_ms(self, ms):
        self.jetzt += ms


class FakePin:
    IN = "IN"
    PULL_UP = "PULL_UP"
    PULL_DOWN = "PULL_DOWN"

    # Wird pro Test gesetzt: liefert den Pegel zur aktuellen Zeit
    pegel_funktion = None

    def __init__(self, nummer, modus, pull=None):
        self.nummer = nummer
        self.modus = modus
        self.pull = pull

    def value(self):
        return FakePin.pegel_funktion()


machine = types.ModuleType("machine")
machine.Pin = FakePin
spec = importlib.util.spec_from_file_location(
    "nitbw_datensammler_test", Path(__file__).with_name("nitbw_datensammler.py")
)
datensammler = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {"machine": machine}):
    spec.loader.exec_module(datensammler)


PRELLZEIT_MS = 10


class TasterSimulation:
    """Taster mit Druckintervallen (start_ms, ende_ms) und Prellen an beiden Flanken."""

    def __init__(self, uhr, druecke, pegel_gedrueckt):
        self.uhr = uhr
        self.druecke = druecke
        self.pegel_gedrueckt = pegel_gedrueckt
        self.zeitlimit = druecke[-1][1] + 5000 if druecke else 5000

    def pegel(self):
        t = self.uhr.jetzt
        if t > self.zeitlimit:
            raise TimeoutError("Warteschleife haengt (t = {} ms)".format(t))
        gedrueckt = False
        for start, ende in self.druecke:
            if start <= t < ende:
                gedrueckt = True
            # Prellen: in den ersten ms nach jeder Flanke wechselt der Pegel
            if start <= t < start + PRELLZEIT_MS or ende <= t < ende + PRELLZEIT_MS:
                gedrueckt = (t // 2) % 2 == 0
                break
        return self.pegel_gedrueckt if gedrueckt else 1 - self.pegel_gedrueckt


def druckliste(dauern_ms, abstand_ms=400, beginn_ms=300):
    druecke = []
    t = beginn_ms
    for dauer in dauern_ms:
        druecke.append((t, t + dauer))
        t += dauer + abstand_ms
    return druecke


class DatenSammlerTasterTest(unittest.TestCase):
    def setUp(self):
        self.uhr = FakeUhr()
        zeit_patch = patch.object(datensammler, "time", self.uhr)
        zeit_patch.start()
        self.addCleanup(zeit_patch.stop)
        self.ordner = tempfile.TemporaryDirectory()
        self.addCleanup(self.ordner.cleanup)
        self.csv = os.path.join(self.ordner.name, "daten.csv")

    def _sammle(self, sammler, druecke, pegel_gedrueckt):
        taster = TasterSimulation(self.uhr, druecke, pegel_gedrueckt)
        FakePin.pegel_funktion = taster.pegel
        messzeiten = []

        def messen():
            messzeiten.append(self.uhr.jetzt)
            return [1.0, 2.0]

        with contextlib.redirect_stdout(io.StringIO()):
            sammler.sammle(messen, {1: "A"}, messungen_pro_label=len(druecke))
        return messzeiten

    def _pruefe_messungen(self, messzeiten, druecke):
        self.assertEqual(len(messzeiten), len(druecke))
        for zeit, (start, ende) in zip(messzeiten, druecke):
            # Messung erst nach dem Loslassen, vor dem naechsten Druck
            self.assertGreaterEqual(zeit, ende)
        for zeit, (start, _) in zip(messzeiten, druecke[1:]):
            self.assertLess(zeit, start)

    def test_standard_taster_gegen_gnd(self):
        sammler = datensammler.DatenSammler(12, csv_datei=self.csv)
        self.assertEqual(sammler.taster.pull, FakePin.PULL_UP)
        druecke = druckliste([90, 150, 230, 310, 400, 480, 550, 620, 700, 120, 260, 640])
        messzeiten = self._sammle(sammler, druecke, pegel_gedrueckt=0)
        self._pruefe_messungen(messzeiten, druecke)

    def test_taster_gegen_3v3(self):
        sammler = datensammler.DatenSammler(
            4, csv_datei=self.csv, taster_active_low=False)
        self.assertEqual(sammler.taster.pull, FakePin.PULL_DOWN)
        druecke = druckliste([90, 150, 230, 310, 400, 480, 550, 620, 700, 120, 260, 640])
        messzeiten = self._sammle(sammler, druecke, pegel_gedrueckt=1)
        self._pruefe_messungen(messzeiten, druecke)

    def test_langer_druck_ergibt_eine_messung(self):
        for active_low, pegel in ((True, 0), (False, 1)):
            with self.subTest(taster_active_low=active_low):
                self.uhr.jetzt = 0
                sammler = datensammler.DatenSammler(
                    4, csv_datei=self.csv, taster_active_low=active_low)
                druecke = [(300, 3300)]
                messzeiten = self._sammle(sammler, druecke, pegel)
                self._pruefe_messungen(messzeiten, druecke)

    def test_aufruf_ohne_neuen_parameter_unveraendert(self):
        sammler = datensammler.DatenSammler(12, self.csv, ["a", "b", "label"], ";")
        self.assertEqual(sammler.taster.pull, FakePin.PULL_UP)
        self.assertEqual(sammler.separator, ";")
        with open(self.csv) as f:
            self.assertEqual(f.read(), "a;b;label\n")

    def test_csv_inhalt(self):
        sammler = datensammler.DatenSammler(
            4, csv_datei=self.csv, spaltennamen=["x", "y", "label"],
            taster_active_low=False)
        self._sammle(sammler, druckliste([200, 200]), pegel_gedrueckt=1)
        with open(self.csv) as f:
            self.assertEqual(f.read(), "x,y,label\n1.0,2.0,1.0\n1.0,2.0,1.0\n")


if __name__ == "__main__":
    unittest.main()
