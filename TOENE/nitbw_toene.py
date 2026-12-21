"""
NIT Bibliothek: TOENE - Melodien aus Notenlisten mit deutscher Notation
Fuer ESP32 mit MicroPython

Version:    2.2.3
Autor:      Stephan Juchem, Volker Rust / nitbw
Lizenz:     MIT (siehe LICENSE)
Erstellt:   2026-03

Spielt einzelne Noten und komplette Lied-Listen im Format (note, dauer).
Verwendet Notennamen wie C4, F#4, H4 oder P (Pause) mit BPM fuer Viertelnoten.
Standard ist die deutsche Notation (H4 = 494 Hz, B4 = A#4 = 466 Hz).
Mit notation="englisch" gilt B4 = 494 Hz wie in englischen Notenquellen.
"""

from machine import PWM
from time import sleep


# Frequenzen in Hz mit deutschen Notennamen (H statt englisch B)
_FREQ_DEUTSCH = {
    "C1": 33, "C#1": 35, "D1": 37, "D#1": 39, "E1": 41, "F1": 44,
    "F#1": 46, "G1": 49, "G#1": 52, "A1": 55, "A#1": 58, "H1": 62,
    "C2": 65, "C#2": 69, "D2": 73, "D#2": 78, "E2": 82, "F2": 87,
    "F#2": 93, "G2": 98, "G#2": 104, "A2": 110, "A#2": 117, "H2": 123,
    "C3": 131, "C#3": 139, "D3": 147, "D#3": 156, "E3": 165, "F3": 175,
    "F#3": 185, "G3": 196, "G#3": 208, "A3": 220, "A#3": 233, "H3": 247,
    "C4": 262, "C#4": 277, "D4": 294, "D#4": 311, "E4": 330, "F4": 349,
    "F#4": 370, "G4": 392, "G#4": 415, "A4": 440, "A#4": 466, "H4": 494,
    "C5": 523, "C#5": 554, "D5": 587, "D#5": 622, "E5": 659, "F5": 698,
    "F#5": 740, "G5": 784, "G#5": 831, "A5": 880, "A#5": 932, "H5": 988,
    "C6": 1047, "C#6": 1109, "D6": 1175, "D#6": 1245, "E6": 1319,
    "F6": 1397, "F#6": 1480, "G6": 1568, "G#6": 1661, "A6": 1760,
    "A#6": 1865, "H6": 1976, "C7": 2093, "C#7": 2217, "D7": 2349,
    "D#7": 2489, "E7": 2637, "F7": 2794, "F#7": 2960, "G7": 3136,
    "G#7": 3322, "A7": 3520, "A#7": 3729, "H7": 3951,
    "P": 1,
}

# Im Deutschen ist B das um einen Halbton erniedrigte H, also gleich A#
for _oktave in range(1, 8):
    _FREQ_DEUTSCH["B{}".format(_oktave)] = _FREQ_DEUTSCH["A#{}".format(_oktave)]

# Englische Notation: B ist der Ton, der im Deutschen H heisst
_FREQ_ENGLISCH = {}
for _name, _frequenz in _FREQ_DEUTSCH.items():
    if _name[0] == "H":
        _FREQ_ENGLISCH["B" + _name[1:]] = _frequenz
    elif _name[0] != "B":
        _FREQ_ENGLISCH[_name] = _frequenz


class TOENE:
    """
    Spielt Melodien aus Tupel-Listen ueber einen PWM-Lautsprecher.

    Unterstuetzte Hardware:
    - Passiver Piezo-Lautsprecher
    - PWM-faehige GPIO-Pins am ESP32

    Schnittstelle: PWM
    """

    def __init__(self, pin, geschwindigkeit=60, notation="deutsch", bpm=None):
        if notation == "deutsch":
            self._freq = _FREQ_DEUTSCH
        elif notation == "englisch":
            self._freq = _FREQ_ENGLISCH
        else:
            raise ValueError("notation muss 'deutsch' oder 'englisch' sein")
        self._notation = notation

        self._pwm = PWM(pin)
        self._pwm.freq(1)
        self._set_duty_off()
        if bpm is not None:
            geschwindigkeit = bpm
        self.set_geschwindigkeit(geschwindigkeit)

    def _set_duty_on(self):
        try:
            self._pwm.duty_u16(32768)
        except AttributeError:
            self._pwm.duty(512)

    def _set_duty_off(self):
        try:
            self._pwm.duty_u16(0)
        except AttributeError:
            self._pwm.duty(0)

    def set_geschwindigkeit(self, bpm):
        """Setzt das Tempo in Viertelnoten pro Minute (20-300, sonst 60)."""
        bpm = int(bpm)
        self._geschwindigkeit = bpm if 20 <= bpm <= 300 else 60

    def set_bpm(self, bpm):
        """Alias fuer set_geschwindigkeit."""
        self.set_geschwindigkeit(bpm)

    def get_geschwindigkeit(self):
        """Liefert das aktuelle Tempo in Viertelnoten pro Minute."""
        return self._geschwindigkeit

    def get_bpm(self):
        """Alias fuer get_geschwindigkeit."""
        return self.get_geschwindigkeit()

    def ton(self, note):
        """Spielt ein Tupel (notenname, Anteil einer ganzen Note)."""
        hoehe, dauer = note
        if hoehe not in self._freq:
            raise ValueError("Unbekannte Note: {} (Notation: {})".format(
                hoehe, self._notation))
        dauer_s = float(dauer) * 4.0 * 60.0 / self._geschwindigkeit
        if dauer_s < 0:
            raise ValueError("Notendauer darf nicht negativ sein")

        self._pwm.freq(self._freq[hoehe])
        if hoehe == "P":
            self._set_duty_off()
            sleep(dauer_s)
        else:
            trennpause = min(0.01, dauer_s / 2.0)
            self._set_duty_on()
            sleep(dauer_s - trennpause)
            self._set_duty_off()
            sleep(trennpause)

    def spiele_lied(self, lied):
        """Spielt eine Liste aus Noten-Tupeln nacheinander ab."""
        for note in lied:
            self.ton(note)

    def stop(self):
        """Schaltet den Lautsprecher stumm."""
        self._set_duty_off()

    # Rueckwaertskompatible Aliase zur alten Music-API
    def tone(self, note):
        self.ton(note)

    def noTone(self):
        self.stop()


class Music(TOENE):
    """Kompatibilitaetsklasse zur alten TOENE/music.py API."""


__all__ = ["TOENE", "Music"]
