"""
NIT Bibliothek: SCD30 / SCD4x - CO2-, Temperatur- und Feuchtemessung
Fuer ESP32 mit MicroPython

Version:    1.1.0
Autor:      Volker Rust, Stephan Juchem / nitbw
Lizenz:     MIT (siehe LICENSE)
Erstellt:   2026-12

Steuert die Sensirion-CO2-Sensoren SCD30 (NDIR) und SCD40/SCD41
(photoakustisch) direkt mit den I2C-Befehlen aus den Sensirion-Datenblaettern,
ohne Fremdbibliotheken. Der Sensortyp wird mit chip='scd30' oder chip='scd41'
gewaehlt. Messen, Kalibrieren und alle Didaktikfunktionen (Rohdaten, CRC,
Zahlenformate, CO2-Ampel, Trend, Umrechnungen) sind fuer beide Typen gleich.
"""

from time import sleep_ms, ticks_ms, ticks_diff
import math
import struct


# ============================================================================
# Befehle laut Sensirion SCD30 Interface Description (I2C)
# ============================================================================

_SCD30_START = 0x0010         # Dauermessung starten (Argument: Luftdruck in mbar)
_SCD30_STOP = 0x0104          # Dauermessung stoppen
_SCD30_INTERVALL = 0x4600     # Messintervall setzen/lesen (2-1800 s)
_SCD30_DATEN_BEREIT = 0x0202  # Liegt eine neue Messung vor? (1 = ja)
_SCD30_MESSWERTE = 0x0300     # Messwerte lesen (18 Bytes, Gleitkommazahlen)
_SCD30_ASC = 0x5306           # Automatische Selbstkalibrierung an/aus
_SCD30_FRC = 0x5204           # Kalibrierung mit Referenzwert (400-2000 ppm)
_SCD30_TEMP_OFFSET = 0x5403   # Temperatur-Offset in 0.01 K
_SCD30_HOEHE = 0x5102         # Hoehe ueber dem Meeresspiegel in m
_SCD30_FIRMWARE = 0xD100      # Firmware-Version lesen
_SCD30_RESET = 0xD304         # Neustart des Sensors

# ============================================================================
# Befehle laut Sensirion SCD4x Datenblatt (SCD40 / SCD41)
# Der SCD4x nimmt waehrend der Dauermessung nur Messwerte, "Daten bereit",
# Luftdruck und Stopp an. Alle Einstellungen gehen nur im Leerlauf.
# ============================================================================

_SCD4X_START = 0x21B1         # Dauermessung starten (alle 5 s)
_SCD4X_START_SPARSAM = 0x21AC # Stromsparende Dauermessung (alle 30 s)
_SCD4X_STOP = 0x3F86          # Dauermessung stoppen (dauert 500 ms)
_SCD4X_DATEN_BEREIT = 0xE4B8  # Untere 11 Bit ungleich 0 -> neue Messung
_SCD4X_MESSWERTE = 0xEC05     # Messwerte lesen (9 Bytes, Ganzzahlen)
_SCD4X_TEMP_OFFSET_SET = 0x241D   # Temperatur-Offset setzen
_SCD4X_TEMP_OFFSET_GET = 0x2318   # Temperatur-Offset lesen
_SCD4X_HOEHE_SET = 0x2427     # Hoehe ueber dem Meeresspiegel setzen
_SCD4X_HOEHE_GET = 0x2322     # Hoehe ueber dem Meeresspiegel lesen
_SCD4X_LUFTDRUCK = 0xE000     # Luftdruck in hPa (auch waehrend der Messung)
_SCD4X_FRC = 0x362F           # Kalibrierung mit Referenzwert (dauert 400 ms)
_SCD4X_ASC_SET = 0x2416       # Automatische Selbstkalibrierung an/aus
_SCD4X_ASC_GET = 0x2313       # Automatische Selbstkalibrierung lesen
_SCD4X_SPEICHERN = 0x3615     # Einstellungen ins EEPROM schreiben (800 ms)
_SCD4X_SERIENNUMMER = 0x3682  # Seriennummer lesen (3 Worte)
_SCD4X_SELBSTTEST = 0x3639    # Selbsttest (dauert 10 s, 0 = ok)
_SCD4X_REINIT = 0x3646        # Einstellungen aus dem EEPROM neu laden
_SCD4X_EINZEL = 0x219D        # Einzelmessung (nur SCD41, dauert 5 s)
_SCD4X_EINZEL_RHT = 0x2196    # Einzelmessung nur T + RH (nur SCD41, 50 ms)

_WARTEZEIT_MS = 10          # Pause nach jedem Befehl (Datenblatt: > 3 ms)
_BOOT_MS = 2000             # Startzeit nach Einschalten/Reset (Datenblatt: < 2 s)
_VERLAUF_MAX = 60           # Anzahl gespeicherter CO2-Werte fuer den Trend
_CHIPS = ('scd30', 'scd40', 'scd41')


class SCD:
    """
    Misst CO2-Konzentration, Temperatur und Luftfeuchte mit Sensirion-CO2-Sensoren.

    Unterstuetzte Hardware:
    - Sensirion SCD30 (NDIR-CO2-Sensor), Adresse 0x61, chip='scd30'
    - Sensirion SCD41 (photoakustischer CO2-Sensor), Adresse 0x62, chip='scd41'
    - Sensirion SCD40 (wie SCD41, ohne Einzelmessung), Adresse 0x62, chip='scd40'
    - Breakout-Module dieser Sensoren (z. B. Seeed Grove, Adafruit, SparkFun)

    Schnittstelle: I2C (SCD30: max. 100 kHz, empfohlen 50 kHz, mit Clock-Stretching;
                        SCD4x: max. 400 kHz)
    """

    # Leitwerte des Umweltbundesamts (UBA) fuer CO2 in Innenraeumen in ppm
    GRENZE_GELB = 1000      # ab hier hygienisch auffaellig -> lueften
    GRENZE_ROT = 2000       # ab hier hygienisch inakzeptabel -> sofort lueften

    # Konstanten fuer die Umrechnungen
    _M_CO2 = 44.01          # molare Masse von CO2 in g/mol
    _R = 8.314              # universelle Gaskonstante in J/(mol*K)
    _MAGNUS_A = 17.62       # Magnus-Formel ueber Wasser (-45 bis 60 Grad C)
    _MAGNUS_B = 243.12      # in Grad C
    _MAGNUS_E0 = 6.112      # Saettigungsdampfdruck bei 0 Grad C in hPa

    def __init__(self, i2c, chip='scd30', addr=None, intervall_s=2, autostart=True):
        """
        Initialisiert den Sensor und startet auf Wunsch die Dauermessung.

        Args:
            i2c: I2C-Objekt (machine.I2C oder machine.SoftI2C)
            chip: 'scd30', 'scd40' oder 'scd41' (Standard: 'scd30')
            addr: I2C-Adresse (Standard: None = 0x61 beim SCD30, 0x62 beim SCD4x)
            intervall_s: Messintervall in Sekunden (Standard: 2).
                         SCD30: 2-1800 s, None laesst die gespeicherte Einstellung.
                         SCD4x: nur 5 s oder 30 s (stromsparend), Werte unter
                         30 und None ergeben 5 s.
            autostart: Dauermessung sofort starten (Standard: True)
        """
        self.i2c = i2c
        self.chip = chip.lower()
        if self.chip not in _CHIPS:
            raise ValueError("chip muss 'scd30', 'scd40' oder 'scd41' sein")
        self._scd30 = self.chip == 'scd30'
        if addr is None:
            addr = 0x61 if self._scd30 else 0x62
        self.addr = addr
        self._co2 = None
        self._temperatur = None
        self._feuchte = None
        self._verlauf = []
        self._start_ms = None
        self._luftdruck = 0

        if self._scd30:
            # Nach dem Einschalten braucht der Sensor bis zu 2 s -> mehrfach versuchen
            self._kennung = self._warte_auf_sensor(_SCD30_FIRMWARE, 1)
            # Intervall nur schreiben, wenn noetig (wird im Flash des Sensors gespeichert)
            self._intervall_s = self._lesen_wort(_SCD30_INTERVALL)
            if intervall_s is not None and intervall_s != self._intervall_s:
                self.set_intervall(intervall_s)
        else:
            # Laeuft noch eine Messung (z. B. nach einem Neustart des ESP32),
            # nimmt der SCD4x keine anderen Befehle an -> zuerst stoppen.
            try:
                self._schreiben(_SCD4X_STOP, warte_ms=500)
            except OSError:
                pass    # Sensor startet gerade noch, _warte_auf_sensor versucht es weiter
            self._kennung = self._warte_auf_sensor(_SCD4X_SERIENNUMMER, 3)
            if intervall_s is None or intervall_s < 30:
                self._intervall_s = 5
            elif intervall_s == 30:
                self._intervall_s = 30
            else:
                raise ValueError("Der {} misst nur alle 5 s oder alle 30 s. Fuer laengere "
                                 "Abstaende messreihe(pause_s=...) verwenden".format(
                                     self.chip.upper()))

        if autostart:
            self.starten()

    # ========================================================================
    # Interne Kommunikation
    # ========================================================================

    def _befehl(self, cmd, arg=None):
        """Sendet einen 16-Bit-Befehl, optional mit 16-Bit-Argument und CRC."""
        puffer = bytearray([cmd >> 8, cmd & 0xFF])
        if arg is not None:
            daten = bytearray([(arg >> 8) & 0xFF, arg & 0xFF])
            puffer.extend(daten)
            puffer.append(self.crc8(daten))
        self.i2c.writeto(self.addr, puffer)

    def _schreiben(self, cmd, arg=None, warte_ms=_WARTEZEIT_MS):
        """Sendet einen Befehl und wartet, bis der Sensor ihn verarbeitet hat."""
        self._befehl(cmd, arg)
        sleep_ms(warte_ms)

    def _lesen_bytes(self, cmd, anzahl, arg=None, warte_ms=_WARTEZEIT_MS):
        """
        Sendet einen Lesebefehl und liest die Antwort.

        Die Sensoren kennen keinen 'Repeated Start'. Deshalb wird der Befehl in
        einer eigenen Transaktion gesendet und erst nach einer Pause gelesen.
        """
        self._befehl(cmd, arg)
        sleep_ms(warte_ms)
        return self.i2c.readfrom(self.addr, anzahl)

    def _pruefe_crc(self, roh):
        """Prueft jede Dreiergruppe (2 Datenbytes + 1 CRC-Byte)."""
        for i in range(0, len(roh), 3):
            if self.crc8(roh[i:i + 2]) != roh[i + 2]:
                raise OSError("{}: Pruefsummenfehler (CRC) - Uebertragung gestoert".format(
                    self.chip.upper()))

    def _lesen_worte(self, cmd, anzahl=1, arg=None, warte_ms=_WARTEZEIT_MS):
        """Liest mehrere 16-Bit-Worte (mit CRC-Pruefung)."""
        roh = self._lesen_bytes(cmd, 3 * anzahl, arg, warte_ms)
        self._pruefe_crc(roh)
        return [(roh[i] << 8) | roh[i + 1] for i in range(0, len(roh), 3)]

    def _lesen_wort(self, cmd, arg=None, warte_ms=_WARTEZEIT_MS):
        """Liest ein 16-Bit-Wort (mit CRC-Pruefung)."""
        return self._lesen_worte(cmd, 1, arg, warte_ms)[0]

    def _warte_auf_sensor(self, cmd, anzahl):
        """Wartet bis zu 2 s auf eine Antwort und liefert die gelesenen Worte."""
        start = ticks_ms()
        while True:
            try:
                return self._lesen_worte(cmd, anzahl)
            except OSError:
                if ticks_diff(ticks_ms(), start) > _BOOT_MS:
                    raise RuntimeError(
                        "{} nicht gefunden (Adresse 0x{:02X}). Verkabelung, Pull-ups, "
                        "I2C-Takt und chip-Angabe pruefen.".format(self.chip.upper(), self.addr))
                sleep_ms(200)

    def _warte_auf_daten(self, timeout_ms=None):
        """Wartet, bis der Sensor eine neue Messung meldet."""
        if timeout_ms is None:
            timeout_ms = self._intervall_s * 1000 + 2000
        start = ticks_ms()
        while not self.daten_bereit():
            if ticks_diff(ticks_ms(), start) > timeout_ms:
                raise OSError("{}: keine neue Messung - laeuft die Dauermessung? "
                              "starten() aufrufen".format(self.chip.upper()))
            sleep_ms(100)

    def _lies_messwerte(self):
        """Liest die Rohbytes einer Messung (SCD30: 18 Bytes, SCD4x: 9 Bytes)."""
        if self._scd30:
            return self._lesen_bytes(_SCD30_MESSWERTE, 18)
        return self._lesen_bytes(_SCD4X_MESSWERTE, 9)

    @staticmethod
    def _umrechnen(roh):
        """
        Wandelt Rohbytes ohne CRC-Pruefung in Messwerte um.

        18 Bytes (SCD30): drei 32-Bit-Gleitkommazahlen.
        9 Bytes (SCD4x): drei 16-Bit-Ganzzahlen, Umrechnung laut Datenblatt.
        """
        daten = bytearray()
        for i in range(0, len(roh), 3):
            daten.extend(roh[i:i + 2])
        if len(roh) == 18:
            return struct.unpack('>fff', daten)
        co2, roh_t, roh_rh = struct.unpack('>HHH', daten)
        return (float(co2), -45 + 175 * roh_t / 65535, 100 * roh_rh / 65535)

    def _auswerten(self, roh, mit_co2=True):
        """Prueft die Rohbytes, wandelt sie in Messwerte um und merkt sie sich."""
        self._pruefe_crc(roh)
        co2, temperatur, feuchte = self._umrechnen(roh)
        self._temperatur = round(temperatur, 2)
        self._feuchte = round(feuchte, 1)
        if not mit_co2:
            return (None, self._temperatur, self._feuchte)

        self._co2 = round(co2, 1)
        self._verlauf.append((ticks_ms(), co2))
        if len(self._verlauf) > _VERLAUF_MAX:
            self._verlauf.pop(0)
        return (self._co2, self._temperatur, self._feuchte)

    def _aktualisieren(self):
        """Liest eine neue Messung, falls vorhanden (beim ersten Mal: warten)."""
        if self._co2 is None or self.daten_bereit():
            self.messen()

    def _nur(self, chips, name):
        """Meldet einen verstaendlichen Fehler, wenn der Sensor die Funktion nicht kennt."""
        if self.chip not in chips:
            raise NotImplementedError("{}() gibt es nur beim {}, nicht beim {}".format(
                name, " / ".join(c.upper() for c in chips), self.chip.upper()))

    def _scd4x_start(self):
        """Startet die Dauermessung des SCD4x im eingestellten Modus."""
        self._schreiben(_SCD4X_START_SPARSAM if self._intervall_s == 30 else _SCD4X_START)
        self._start_ms = ticks_ms()

    def _scd4x_pause(self):
        """
        Stoppt eine laufende Messung des SCD4x (Einstellungen gehen nur im Leerlauf).

        Returns:
            bool: True, wenn vorher gemessen wurde (fuer _scd4x_weiter)
        """
        lief = self._start_ms is not None
        if lief:
            self._schreiben(_SCD4X_STOP, warte_ms=500)
            self._start_ms = None
        return lief

    def _scd4x_weiter(self, lief):
        """Startet die Messung wieder, wenn sie vor _scd4x_pause lief."""
        if lief:
            self._scd4x_start()

    def _scd4x_lesen(self, cmd):
        """Liest eine Einstellung des SCD4x (Messung wird kurz unterbrochen)."""
        lief = self._scd4x_pause()
        try:
            return self._lesen_wort(cmd)
        finally:
            self._scd4x_weiter(lief)

    def _scd4x_setzen(self, cmd_set, cmd_get, wert):
        """
        Setzt eine Einstellung des SCD4x und speichert sie im EEPROM.

        Geschrieben wird nur, wenn sich der Wert aendert (das EEPROM haelt
        laut Datenblatt mindestens 2000 Schreibvorgaenge aus).
        """
        lief = self._scd4x_pause()
        try:
            if self._lesen_wort(cmd_get) != wert:
                self._schreiben(cmd_set, wert)
                self._schreiben(_SCD4X_SPEICHERN, warte_ms=800)
        finally:
            self._scd4x_weiter(lief)

    # ========================================================================
    # Grundmessungen
    # ========================================================================

    def daten_bereit(self):
        """
        Prueft, ob eine neue Messung abgeholt werden kann.

        Returns:
            bool: True wenn neue Messwerte vorliegen
        """
        if self._scd30:
            return self._lesen_wort(_SCD30_DATEN_BEREIT) == 1
        return (self._lesen_wort(_SCD4X_DATEN_BEREIT) & 0x07FF) != 0

    def messen(self, timeout_ms=None):
        """
        Wartet auf die naechste Messung und liest CO2, Temperatur und Feuchte.

        Der Sensor misst selbststaendig im eingestellten Intervall
        (SCD30 Standard 2 s, SCD4x 5 s). Diese Methode blockiert, bis eine
        neue Messung vorliegt.

        Args:
            timeout_ms: Maximale Wartezeit in ms (Standard: Intervall + 2 s)

        Returns:
            tuple: (co2_ppm, temperatur_c, feuchte_prozent)

        Raises:
            OSError: bei Uebertragungsfehler oder wenn keine Messung kommt
        """
        self._warte_auf_daten(timeout_ms)
        return self._auswerten(self._lies_messwerte())

    def messen_co2(self):
        """
        Liefert die aktuellste CO2-Konzentration.

        Liegt eine neue Messung vor, wird sie gelesen, sonst kommt der letzte
        Wert. So koennen messen_co2(), messen_temperatur() und messen_feuchte()
        direkt nacheinander aufgerufen werden, ohne jeweils zu warten.

        Returns:
            float: CO2 in ppm (parts per million)
        """
        self._aktualisieren()
        return self._co2

    def messen_temperatur(self):
        """
        Liefert die aktuellste Temperatur (siehe messen_co2).

        Returns:
            float: Temperatur in Grad C
        """
        self._aktualisieren()
        return self._temperatur

    def messen_feuchte(self):
        """
        Liefert die aktuellste relative Luftfeuchte (siehe messen_co2).

        Returns:
            float: relative Luftfeuchte in %
        """
        self._aktualisieren()
        return self._feuchte

    def messreihe(self, n=10, pause_s=0, ausgabe=True):
        """
        Nimmt eine Messreihe auf, z. B. fuer ein Experiment oder ein Diagramm.

        Mit ausgabe=True wird jede Zeile im CSV-Format (Trennzeichen ;)
        ausgegeben und kann direkt in eine Tabellenkalkulation kopiert werden.

        Args:
            n: Anzahl der Messungen (Standard: 10)
            pause_s: zusaetzliche Pause zwischen den Messungen in s
                     (Standard: 0 = jede neue Messung des Sensors)
            ausgabe: Werte waehrend der Messung ausgeben (Standard: True)

        Returns:
            list: Liste von Tupeln (zeit_s, co2_ppm, temperatur_c, feuchte_prozent)
        """
        werte = []
        start = ticks_ms()
        if ausgabe:
            print("zeit_s;co2_ppm;temperatur_c;feuchte_prozent")
        for i in range(n):
            if i > 0 and pause_s > 0:
                sleep_ms(int(pause_s * 1000))
            co2, temperatur, feuchte = self.messen()
            zeit_s = round(ticks_diff(ticks_ms(), start) / 1000, 1)
            werte.append((zeit_s, co2, temperatur, feuchte))
            if ausgabe:
                print("{:.1f};{:.1f};{:.2f};{:.1f}".format(zeit_s, co2, temperatur, feuchte))
        return werte

    def einzelmessung(self, nur_temperatur_feuchte=False):
        """
        Fuehrt eine einzelne Messung aus und liefert das Ergebnis (nur SCD41).

        Zwischen den Messungen ist der Sensor im Leerlauf und braucht kaum
        Strom, ideal fuer Batteriebetrieb (z. B. eine Messung alle 5 Minuten).
        Eine laufende Dauermessung wird dafuer gestoppt. Laut Datenblatt ist
        die erste Einzelmessung nach dem Einschalten ungenau: verwerfen!

        Args:
            nur_temperatur_feuchte: True = nur Temperatur und Feuchte messen
                                    (50 ms statt 5 s, CO2 ist dann None)

        Returns:
            tuple: (co2_ppm, temperatur_c, feuchte_prozent)
        """
        self._nur(('scd41',), 'einzelmessung')
        self._scd4x_pause()
        if nur_temperatur_feuchte:
            self._schreiben(_SCD4X_EINZEL_RHT, warte_ms=50)
        else:
            self._schreiben(_SCD4X_EINZEL, warte_ms=5000)
        return self._auswerten(self._lies_messwerte(), mit_co2=not nur_temperatur_feuchte)

    # ========================================================================
    # Messung steuern und Einstellungen
    # ========================================================================

    def starten(self, luftdruck_mbar=0):
        """
        Startet die Dauermessung.

        SCD30: bleibt auch nach Stromausfall aktiv.
        SCD4x: muss nach jedem Einschalten neu gestartet werden
               (der Konstruktor erledigt das mit autostart=True).

        Args:
            luftdruck_mbar: Luftdruck fuer die Druckkompensation in mbar (= hPa).
                            0 = keine Angabe, sonst SCD30: 700-1400, SCD4x: 700-1200.
        """
        luftdruck_mbar = int(round(luftdruck_mbar))
        if self._scd30:
            if luftdruck_mbar != 0 and not 700 <= luftdruck_mbar <= 1400:
                raise ValueError("Luftdruck muss 0 (aus) oder 700-1400 mbar sein")
            self._schreiben(_SCD30_START, luftdruck_mbar)
            self._luftdruck = luftdruck_mbar
            if self._start_ms is None:
                self._start_ms = ticks_ms()
        else:
            if luftdruck_mbar != 0:
                self.set_luftdruck(luftdruck_mbar)
            if self._start_ms is None:
                self._scd4x_start()

    def stoppen(self):
        """Stoppt die Dauermessung (spart Strom, Sensor bleibt ansprechbar)."""
        if self._scd30:
            self._schreiben(_SCD30_STOP)
            self._start_ms = None
        else:
            self._scd4x_pause()

    def set_luftdruck(self, mbar):
        """
        Setzt den aktuellen Luftdruck fuer eine genauere CO2-Messung.

        Ideal mit einem BME280 oder BMP280 (Luftdruck in hPa = mbar).
        Der Befehl wird nur gesendet, wenn sich der Wert geaendert hat.
        Ein gesetzter Luftdruck hat Vorrang vor set_hoehe().
        Beim SCD4x laeuft die Messung dabei ohne Unterbrechung weiter;
        ausschalten (0) geht dort nur mit reset().

        Args:
            mbar: Luftdruck in mbar bzw. hPa (SCD30: 700-1400, 0 = aus;
                  SCD4x: 700-1200)
        """
        mbar = int(round(mbar))
        if mbar == self._luftdruck:
            return
        if self._scd30:
            self.starten(mbar)
            return
        if mbar == 0:
            return      # SCD4x: kein Befehl zum Ausschalten, siehe reset()
        if not 700 <= mbar <= 1200:
            raise ValueError("Luftdruck muss beim {} zwischen 700 und 1200 hPa liegen".format(
                self.chip.upper()))
        self._schreiben(_SCD4X_LUFTDRUCK, mbar)
        self._luftdruck = mbar

    def set_intervall(self, sekunden):
        """
        Setzt das Messintervall der Dauermessung.

        SCD30: 2-1800 s, wird im Flash des Sensors gespeichert. Nicht in einer
               Schleife aufrufen! Fuer kalibrieren() empfiehlt Sensirion 2 s.
        SCD4x: nur 5 s (normal) oder 30 s (stromsparend), nicht gespeichert.

        Args:
            sekunden: Intervall in Sekunden
        """
        sekunden = int(sekunden)
        if self._scd30:
            if not 2 <= sekunden <= 1800:
                raise ValueError("Intervall muss zwischen 2 und 1800 s liegen")
            self._schreiben(_SCD30_INTERVALL, sekunden)
            self._intervall_s = sekunden
            return
        if sekunden not in (5, 30):
            raise ValueError("Der {} misst nur alle 5 s oder (stromsparend) alle 30 s".format(
                self.chip.upper()))
        if sekunden != self._intervall_s:
            lief = self._scd4x_pause()
            self._intervall_s = sekunden
            self._scd4x_weiter(lief)

    def lese_intervall(self):
        """
        Returns:
            int: eingestelltes Messintervall in Sekunden
        """
        if self._scd30:
            self._intervall_s = self._lesen_wort(_SCD30_INTERVALL)
        return self._intervall_s

    def set_hoehe(self, meter):
        """
        Setzt die Hoehe ueber dem Meeresspiegel fuer die CO2-Kompensation.

        Wird im Sensor gespeichert. Ist ein Luftdruck gesetzt
        (starten/set_luftdruck), ignoriert der Sensor die Hoehe.

        Args:
            meter: Hoehe ueber dem Meeresspiegel in m (z. B. 110),
                   SCD30: 0-65535, SCD4x: 0-3000
        """
        meter = int(meter)
        if self._scd30:
            if not 0 <= meter <= 65535:
                raise ValueError("Hoehe muss zwischen 0 und 65535 m liegen")
            self._schreiben(_SCD30_HOEHE, meter)
        else:
            if not 0 <= meter <= 3000:
                raise ValueError("Hoehe muss beim {} zwischen 0 und 3000 m liegen".format(
                    self.chip.upper()))
            self._scd4x_setzen(_SCD4X_HOEHE_SET, _SCD4X_HOEHE_GET, meter)

    def lese_hoehe(self):
        """
        Returns:
            int: eingestellte Hoehe ueber dem Meeresspiegel in m
        """
        if self._scd30:
            return self._lesen_wort(_SCD30_HOEHE)
        return self._scd4x_lesen(_SCD4X_HOEHE_GET)

    def set_temperatur_offset(self, kelvin):
        """
        Setzt den Temperatur-Offset gegen die Eigenerwaermung des Sensors.

        Der Sensor zieht den Offset von seiner Temperatur ab und korrigiert
        damit auch die Luftfeuchte. Nur positive Werte sind moeglich.
        Wird im Sensor gespeichert. Bequemer: kalibrieren_temperatur().
        Werkseinstellung: SCD30 0 K, SCD4x 4 K.

        Args:
            kelvin: Offset in K (z. B. 1.5 = Anzeige wird 1.5 Grad kuehler),
                    SCD4x: hoechstens 20 K
        """
        if kelvin < 0:
            raise ValueError("Temperatur-Offset kann nicht negativ sein")
        if self._scd30:
            wert = int(round(kelvin * 100))
            if wert > 65535:
                raise ValueError("Temperatur-Offset zu gross")
            self._schreiben(_SCD30_TEMP_OFFSET, wert)
        else:
            if kelvin > 20:
                raise ValueError("Temperatur-Offset darf beim {} hoechstens 20 K sein".format(
                    self.chip.upper()))
            # SCD4x: Offset in Stufen von 175/65535 K (wie die Temperatur selbst)
            wert = int(round(kelvin * 65535 / 175))
            self._scd4x_setzen(_SCD4X_TEMP_OFFSET_SET, _SCD4X_TEMP_OFFSET_GET, wert)

    def lese_temperatur_offset(self):
        """
        Returns:
            float: eingestellter Temperatur-Offset in K
        """
        if self._scd30:
            return self._lesen_wort(_SCD30_TEMP_OFFSET) / 100
        return round(self._scd4x_lesen(_SCD4X_TEMP_OFFSET_GET) * 175 / 65535, 2)

    def set_auto_kalibrierung(self, an):
        """
        Schaltet die automatische Selbstkalibrierung (ASC) ein oder aus.

        Die ASC nimmt an, dass der Sensor regelmaessig Frischluft (ca. 420 ppm)
        sieht. SCD30: taeglich mindestens 1 Stunde, erste Kalibrierung nach
        7 Tagen. SCD4x: mindestens einmal pro Woche, erste Kalibrierung nach
        ca. 2 Tagen. In Raeumen, die nie richtig gelueftet werden, besser
        ausschalten und kalibrieren() nutzen.

        Args:
            an: True = ein, False = aus (Werkseinstellung: SCD30 aus, SCD4x an)
        """
        wert = 1 if an else 0
        if self._scd30:
            self._schreiben(_SCD30_ASC, wert)
        else:
            self._scd4x_setzen(_SCD4X_ASC_SET, _SCD4X_ASC_GET, wert)

    def lese_auto_kalibrierung(self):
        """
        Returns:
            bool: True wenn die automatische Selbstkalibrierung aktiv ist
        """
        if self._scd30:
            return self._lesen_wort(_SCD30_ASC) == 1
        return self._scd4x_lesen(_SCD4X_ASC_GET) == 1

    def lese_kalibrierwert(self):
        """
        Liest den zuletzt mit kalibrieren() gesetzten Referenzwert (nur SCD30).

        Nach einem Stromausfall liefert der Sensor wieder 400 ppm, die
        Kalibrierung selbst bleibt aber erhalten.

        Returns:
            int: Referenzwert in ppm
        """
        self._nur(('scd30',), 'lese_kalibrierwert')
        return self._lesen_wort(_SCD30_FRC)

    def firmware_version(self):
        """
        Returns:
            str: Firmware-Version des SCD30, z. B. '3.66' (nur SCD30)
        """
        self._nur(('scd30',), 'firmware_version')
        return "{}.{}".format(self._kennung[0] >> 8, self._kennung[0] & 0xFF)

    def seriennummer(self):
        """
        Returns:
            str: Seriennummer des SCD4x als Hexadezimalzahl (nur SCD40/SCD41)
        """
        self._nur(('scd40', 'scd41'), 'seriennummer')
        return "{:04X}{:04X}{:04X}".format(*self._kennung)

    def selbsttest(self):
        """
        Fuehrt den eingebauten Selbsttest aus (nur SCD40/SCD41, dauert 10 s).

        Returns:
            bool: True wenn der Sensor in Ordnung ist
        """
        self._nur(('scd40', 'scd41'), 'selbsttest')
        lief = self._scd4x_pause()
        try:
            return self._lesen_wort(_SCD4X_SELBSTTEST, warte_ms=10000) == 0
        finally:
            self._scd4x_weiter(lief)

    def reset(self):
        """
        Startet den Sensor neu und laedt die gespeicherten Einstellungen.

        Eine gesetzte Luftdruck-Kompensation ist danach aus.
        SCD30: wie Aus- und Einschalten, wartet 2 s, die Messung laeuft weiter.
        SCD4x: laedt die Einstellungen aus dem EEPROM neu, eine laufende
               Messung wird danach wieder gestartet.
        """
        if self._scd30:
            self._befehl(_SCD30_RESET)
            sleep_ms(_BOOT_MS)
            self._start_ms = ticks_ms()
        else:
            lief = self._scd4x_pause()
            self._schreiben(_SCD4X_REINIT, warte_ms=30)
            self._scd4x_weiter(lief)
        self._luftdruck = 0

    def zeige_einstellungen(self):
        """Gibt alle Einstellungen des Sensors uebersichtlich aus."""
        # Beim SCD4x die Messung nur einmal fuer alle Abfragen unterbrechen
        lief = False if self._scd30 else self._scd4x_pause()
        try:
            print("=== {} Einstellungen ===".format(self.chip.upper()))
            if self._scd30:
                print("Firmware:             {}".format(self.firmware_version()))
                print("Messintervall:        {} s".format(self.lese_intervall()))
            else:
                print("Seriennummer:         {}".format(self.seriennummer()))
                print("Messintervall:        {} s{}".format(
                    self._intervall_s, " (stromsparend)" if self._intervall_s == 30 else ""))
            print("Auto-Kalibrierung:    {}".format(
                "an" if self.lese_auto_kalibrierung() else "aus"))
            if self._scd30:
                print("Kalibrierwert (FRC):  {} ppm".format(self.lese_kalibrierwert()))
            print("Temperatur-Offset:    {:.2f} K".format(self.lese_temperatur_offset()))
            print("Hoehe ueber NN:       {} m".format(self.lese_hoehe()))
            if self._luftdruck:
                print("Luftdruck-Komp.:      {} mbar".format(self._luftdruck))
            else:
                print("Luftdruck-Komp.:      aus")
        finally:
            if not self._scd30:
                self._scd4x_weiter(lief)

    # ========================================================================
    # Kalibrierung
    # ========================================================================

    def kalibrieren(self, referenz_ppm=420, einlaufzeit_s=None):
        """
        Kalibriert den CO2-Wert auf eine bekannte Konzentration (FRC).

        Aufbau: Sensor ins Freie oder an ein weit offenes Fenster stellen
        (Aussenluft heute ca. 420-430 ppm) und nicht anhauchen.
        Sensirion empfiehlt vorher eine Dauermessung von mindestens
        2 Minuten (SCD30, 2 s Intervall) bzw. 3 Minuten (SCD4x, 5 s Intervall).
        Die Methode wartet deshalb bei Bedarf und zeigt dabei die Messwerte
        an. Die Kalibrierung bleibt auch nach Stromausfall erhalten.

        Args:
            referenz_ppm: tatsaechliche CO2-Konzentration in ppm (400-2000)
            einlaufzeit_s: Mindestlaufzeit vor der Kalibrierung in s
                           (Standard: None = SCD30 120 s, SCD4x 180 s)

        Returns:
            float: Korrektur in ppm (Referenz minus vorher gemessener Wert)
        """
        referenz_ppm = int(referenz_ppm)
        if not 400 <= referenz_ppm <= 2000:
            raise ValueError("Referenzwert muss zwischen 400 und 2000 ppm liegen")
        if einlaufzeit_s is None:
            einlaufzeit_s = 120 if self._scd30 else 180
        if self._scd30 and self._intervall_s != 2:
            print("Hinweis: Sensirion empfiehlt fuer die Kalibrierung 2 s Messintervall.")
        if not self._scd30 and self._intervall_s != 5:
            print("Hinweis: Sensirion empfiehlt fuer die Kalibrierung 5 s Messintervall.")
        if self._start_ms is None:
            self.starten(self._luftdruck if self._scd30 else 0)

        # Einlaufzeit abwarten, damit der Messwert stabil ist
        rest_s = einlaufzeit_s - ticks_diff(ticks_ms(), self._start_ms) // 1000
        if rest_s > 0:
            print("Warte {} s, bis die Messung stabil ist ...".format(rest_s))
            ende = ticks_ms()
            letzte_ausgabe = None
            while ticks_diff(ticks_ms(), ende) < rest_s * 1000:
                co2 = self.messen()[0]
                if letzte_ausgabe is None or ticks_diff(ticks_ms(), letzte_ausgabe) >= 10000:
                    noch = rest_s - ticks_diff(ticks_ms(), ende) // 1000
                    print("  noch {:3d} s   CO2: {:.0f} ppm".format(max(noch, 0), co2))
                    letzte_ausgabe = ticks_ms()

        vorher = self.messen()[0]
        if self._scd30:
            self._schreiben(_SCD30_FRC, referenz_ppm)
            korrektur = round(referenz_ppm - vorher, 1)
        else:
            # SCD4x: Kalibrierung nur im Leerlauf, der Sensor meldet die Korrektur
            # als Zahl mit Versatz 0x8000 (0xFFFF = fehlgeschlagen)
            lief = self._scd4x_pause()
            try:
                antwort = self._lesen_wort(_SCD4X_FRC, arg=referenz_ppm, warte_ms=400)
            finally:
                self._scd4x_weiter(lief)
            if antwort == 0xFFFF:
                raise OSError("{}: Kalibrierung fehlgeschlagen - Sensor vorher mindestens "
                              "3 Minuten messen lassen".format(self.chip.upper()))
            korrektur = float(antwort - 0x8000)
        print("Kalibrierung abgeschlossen.")
        print("Gemessen: {:.0f} ppm, Soll: {} ppm, Korrektur: {:+.0f} ppm".format(
            vorher, referenz_ppm, korrektur))
        return korrektur

    def kalibrieren_temperatur(self, referenz_c):
        """
        Gleicht die Temperatur mit einem genauen Referenzthermometer ab.

        Der Sensor erwaermt sich im Betrieb selbst und misst daher oft etwas
        zu warm. Vorher mindestens 10 Minuten laufen lassen. Berechnet:
        neuer Offset = alter Offset + (gemessen - Referenz).

        Args:
            referenz_c: Temperatur des Referenzthermometers in Grad C

        Returns:
            float: neuer Temperatur-Offset in K
        """
        gemessen = self.messen()[1]
        alt = self.lese_temperatur_offset()
        neu = alt + (gemessen - referenz_c)
        if neu < 0:
            print("Hinweis: Der Sensor misst zu kalt. Ein negativer Offset ist")
            print("nicht moeglich, der Offset wird auf 0 gesetzt.")
            neu = 0
        neu = round(neu, 2)
        self.set_temperatur_offset(neu)
        print("Temperatur gemessen: {:.2f} C, Referenz: {:.2f} C".format(gemessen, referenz_c))
        print("Offset alt: {:.2f} K -> neu: {:.2f} K".format(alt, neu))
        return neu

    # ========================================================================
    # Didaktik: Rohdaten, Pruefsumme und Zahlenformate sichtbar machen
    # ========================================================================

    @staticmethod
    def crc8(daten):
        """
        Berechnet die CRC-8-Pruefsumme nach Sensirion (SCD30 und SCD4x gleich).

        Polynom 0x31 (x^8 + x^5 + x^4 + 1), Startwert 0xFF, ohne Spiegelung
        und ohne Abschluss-XOR. Beispiel aus dem Datenblatt:
        crc8(bytes([0xBE, 0xEF])) = 0x92

        Args:
            daten: Bytes (bytes, bytearray oder Liste von Zahlen 0-255)

        Returns:
            int: Pruefsumme 0-255
        """
        crc = 0xFF
        for byte in daten:
            crc ^= byte
            for _ in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                else:
                    crc = (crc << 1) & 0xFF
        return crc

    @staticmethod
    def erklaere_crc(daten=0xBEEF):
        """
        Zeigt die CRC-8-Berechnung Bit fuer Bit.

        Args:
            daten: 16-Bit-Zahl (z. B. 0xBEEF) oder Bytes/Liste
                   (Standard: Beispiel aus dem Datenblatt, Ergebnis 0x92)

        Returns:
            int: Pruefsumme 0-255
        """
        if isinstance(daten, int):
            daten = bytes([(daten >> 8) & 0xFF, daten & 0xFF])
        print("=== CRC-8 Schritt fuer Schritt ===")
        print("Polynom 0x31 (x^8 + x^5 + x^4 + 1), Startwert 0xFF")
        print("Daten: " + " ".join("{:02X}".format(b) for b in daten))
        crc = 0xFF
        for nr, byte in enumerate(daten):
            print()
            print("Byte {}: 0x{:02X}".format(nr + 1, byte))
            neu = crc ^ byte
            print("  CRC = 0x{:02X} XOR 0x{:02X} = 0x{:02X} = {:08b}".format(crc, byte, neu, neu))
            crc = neu
            for bit in range(8):
                if crc & 0x80:
                    crc = ((crc << 1) ^ 0x31) & 0xFF
                    schritt = "oberstes Bit 1 -> schieben, XOR 0x31"
                else:
                    crc = (crc << 1) & 0xFF
                    schritt = "oberstes Bit 0 -> nur schieben     "
                print("  Bit {}: {} -> {:08b}".format(bit + 1, schritt, crc))
        print()
        print("Pruefsumme: 0x{:02X}".format(crc))
        return crc

    @staticmethod
    def erklaere_float(bits):
        """
        Zerlegt eine 32-Bit-Zahl nach IEEE 754 und berechnet ihren Wert.

        So schickt der SCD30 seine Messwerte. Beispiel aus dem Datenblatt:
        erklaere_float(0x43C80000) ergibt 400.0 (ppm).

        Args:
            bits: 32-Bit-Zahl, z. B. 0x43C80000

        Returns:
            float: Wert der Gleitkommazahl
        """
        vorzeichen = bits >> 31
        exponent = (bits >> 23) & 0xFF
        mantisse = bits & 0x7FFFFF
        b = "{:032b}".format(bits)
        print("  Bits:       {} {} {}".format(b[0], b[1:9], b[9:]))
        print("              V Exponent Mantisse (23 Bit)")
        if exponent == 0 and mantisse == 0:
            print("  Sonderfall: alle Bits 0 -> Wert 0")
            return 0.0
        print("  Vorzeichen: {} -> {}".format(vorzeichen, "negativ" if vorzeichen else "positiv"))
        print("  Exponent:   {} = {} -> {} - 127 = {}".format(
            b[1:9], exponent, exponent, exponent - 127))
        anteil = 1 + mantisse / 8388608     # 8388608 = 2^23
        print("  Mantisse:   1 + {} / 2^23 = {:.6f}".format(mantisse, anteil))
        wert = anteil * 2.0 ** (exponent - 127)
        if vorzeichen:
            wert = -wert
        print("  Wert:       {}{:.6f} * 2^{} = {:.2f}".format(
            "-" if vorzeichen else "", anteil, exponent - 127, wert))
        return wert

    @staticmethod
    def erklaere_umrechnung(roh_temperatur, roh_feuchte):
        """
        Rechnet die 16-Bit-Rohwerte des SCD4x in Grad C und % um.

        Der SCD4x teilt seinen Messbereich in 2^16 - 1 = 65535 gleiche
        Stufen. Beispiel aus dem Datenblatt: 0x6667 -> 25 C, 0x5EB9 -> 37 %.

        Args:
            roh_temperatur: 16-Bit-Rohwert der Temperatur (0-65535)
            roh_feuchte: 16-Bit-Rohwert der Feuchte (0-65535)

        Returns:
            tuple: (temperatur_c, feuchte_prozent)
        """
        temperatur = -45 + 175 * roh_temperatur / 65535
        feuchte = 100 * roh_feuchte / 65535
        print("  Temperatur: -45 + 175 * {} / 65535 = {:.2f} C".format(
            roh_temperatur, temperatur))
        print("              (Messbereich -45 bis 130 C in 65535 Stufen)")
        print("  Feuchte:    100 * {} / 65535 = {:.2f} %".format(roh_feuchte, feuchte))
        print("              (Messbereich 0 bis 100 % in 65535 Stufen)")
        return (temperatur, feuchte)

    def lese_rohdaten(self, timeout_ms=None):
        """
        Wartet auf die naechste Messung und liefert die Bytes, wie sie ueber
        den I2C-Bus kommen (jeweils 2 Datenbytes + 1 CRC-Byte).
        SCD30: 18 Bytes, SCD4x: 9 Bytes.

        Die Messwerte werden zusaetzlich ausgewertet und gemerkt.

        Args:
            timeout_ms: Maximale Wartezeit in ms (Standard: Intervall + 2 s)

        Returns:
            bytes: Rohbytes der Messung
        """
        self._warte_auf_daten(timeout_ms)
        roh = bytes(self._lies_messwerte())
        try:
            self._auswerten(roh)
        except OSError:
            pass    # CRC-Fehler: Rohdaten trotzdem zurueckgeben (zum Untersuchen)
        return roh

    def erklaere_messung(self, rohdaten=None):
        """
        Zeigt Schritt fuer Schritt, wie aus den Rohbytes die Messwerte werden.

        Das Format wird an der Laenge erkannt, so lassen sich auch Beispiele
        des anderen Sensors entschluesseln:
        - 18 Bytes (SCD30): Pruefsummen -> 32-Bit-Zahlen -> Gleitkommazahlen
        - 9 Bytes (SCD4x): Pruefsummen -> 16-Bit-Zahlen -> Umrechnungsformel

        Args:
            rohdaten: 18 oder 9 Bytes (Standard: None = neue Messung vom Sensor)

        Returns:
            tuple: (co2_ppm, temperatur_c, feuchte_prozent) oder None bei CRC-Fehler
        """
        if rohdaten is None:
            rohdaten = self.lese_rohdaten()
        anzahl = len(rohdaten)
        if anzahl not in (9, 18):
            raise ValueError("Rohdaten muessen 18 Bytes (SCD30) oder 9 Bytes (SCD4x) lang sein")
        teile = anzahl // 9      # Datenworte pro Messwert: 2 (SCD30) oder 1 (SCD4x)
        namen = ("CO2", "Temperatur", "Feuchte")

        print("=== Schritt 1: Rohdaten vom Sensor ({} Bytes, {}) ===".format(
            anzahl, "SCD30" if teile == 2 else "SCD4x"))
        print("Nach je 2 Datenbytes folgt 1 Pruefsummen-Byte (CRC).")
        alles_ok = True
        for i in range(0, anzahl, 3):
            crc = self.crc8(rohdaten[i:i + 2])
            ok = crc == rohdaten[i + 2]
            alles_ok = alles_ok and ok
            name = namen[i // (3 * teile)]
            if teile == 2:
                name += " Teil {}".format(i // 3 % 2 + 1)
            print("  {:<17} {:02X} {:02X} | CRC {:02X}, berechnet {:02X} -> {}".format(
                name, rohdaten[i], rohdaten[i + 1], rohdaten[i + 2],
                crc, "ok" if ok else "FEHLER"))
        if not alles_ok:
            print("Pruefsumme falsch: Die Daten wurden bei der Uebertragung verfaelscht!")
            return None

        print()
        if teile == 2:
            print("=== Schritt 2: Je 4 Datenbytes ergeben eine 32-Bit-Zahl ===")
            zahlen = []
            for k in range(3):
                j = k * 6
                bits = int.from_bytes(bytes([rohdaten[j], rohdaten[j + 1],
                                             rohdaten[j + 3], rohdaten[j + 4]]), 'big')
                zahlen.append(bits)
                print("  {:<10} 0x{:08X}".format(namen[k], bits))

            print()
            print("=== Schritt 3: 32-Bit-Zahl als Gleitkommazahl (IEEE 754) ===")
            werte = []
            for k in range(3):
                print("{}:".format(namen[k]))
                werte.append(self.erklaere_float(zahlen[k]))
        else:
            print("=== Schritt 2: Je 2 Datenbytes ergeben eine 16-Bit-Ganzzahl ===")
            zahlen = []
            for k in range(3):
                wert = (rohdaten[k * 3] << 8) | rohdaten[k * 3 + 1]
                zahlen.append(wert)
                print("  {:<10} 0x{:04X} = {}".format(namen[k], wert, wert))

            print()
            print("=== Schritt 3: Umrechnung laut Datenblatt ===")
            print("  CO2:        Zahl ist direkt der Wert in ppm -> {} ppm".format(zahlen[0]))
            temperatur, feuchte = self.erklaere_umrechnung(zahlen[1], zahlen[2])
            werte = [float(zahlen[0]), temperatur, feuchte]

        print()
        print("=== Ergebnis ===")
        print("  CO2:        {:.1f} ppm".format(werte[0]))
        print("  Temperatur: {:.2f} C".format(werte[1]))
        print("  Feuchte:    {:.1f} %".format(werte[2]))
        return (round(werte[0], 1), round(werte[1], 2), round(werte[2], 1))

    # ========================================================================
    # Didaktik: Luftqualitaet bewerten
    # ========================================================================

    def ampel(self, co2=None, gelb_ab=GRENZE_GELB, rot_ab=GRENZE_ROT):
        """
        Bewertet die Luftqualitaet als CO2-Ampel.

        Standard nach Umweltbundesamt: unter 1000 ppm hygienisch unbedenklich,
        1000-2000 ppm hygienisch auffaellig, ueber 2000 ppm inakzeptabel.

        Args:
            co2: CO2 in ppm (Standard: None = aktueller Messwert)
            gelb_ab: Grenze fuer 'gelb' in ppm (Standard: 1000)
            rot_ab: Grenze fuer 'rot' in ppm (Standard: 2000)

        Returns:
            str: 'gruen', 'gelb' oder 'rot'
        """
        if co2 is None:
            co2 = self.messen_co2()
        if co2 >= rot_ab:
            return 'rot'
        if co2 >= gelb_ab:
            return 'gelb'
        return 'gruen'

    def lueftungsempfehlung(self, co2=None):
        """
        Gibt eine Lueftungsempfehlung passend zur CO2-Ampel.

        Args:
            co2: CO2 in ppm (Standard: None = aktueller Messwert)

        Returns:
            str: Empfehlungstext
        """
        farbe = self.ampel(co2)
        if farbe == 'rot':
            return "Luft schlecht - sofort stosslueften!"
        if farbe == 'gelb':
            return "Luft maessig - bitte lueften"
        return "Luft gut - kein Lueften noetig"

    def anstieg_ppm_pro_minute(self, min_punkte=5):
        """
        Berechnet, wie schnell der CO2-Wert steigt oder faellt.

        Verwendet die letzten 60 gelesenen Messwerte und legt eine
        Ausgleichsgerade hinein (lineare Regression). Die Steigung ist der
        Anstieg. Die Werte sammeln sich bei jedem Aufruf einer Messmethode.

        Args:
            min_punkte: Mindestanzahl an Messwerten (Standard: 5)

        Returns:
            float: Anstieg in ppm pro Minute (negativ = CO2 sinkt)
                   oder None, wenn noch zu wenige Werte vorliegen
        """
        self._aktualisieren()
        punkte = self._verlauf
        if len(punkte) < max(min_punkte, 2):
            return None
        t0 = punkte[0][0]
        xs = [ticks_diff(t, t0) / 60000 for t, _ in punkte]    # Minuten
        ys = [c for _, c in punkte]                              # ppm
        if xs[-1] - xs[0] < 0.25:        # weniger als 15 s Messdauer
            return None
        n = len(xs)
        mx = sum(xs) / n
        my = sum(ys) / n
        zaehler = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        nenner = sum((x - mx) ** 2 for x in xs)
        if nenner == 0:
            return None
        return round(zaehler / nenner, 1)

    def minuten_bis(self, grenzwert=GRENZE_GELB):
        """
        Schaetzt, in wie vielen Minuten ein Grenzwert erreicht wird.

        Rechnet mit gleichbleibendem Anstieg (lineares Modell). In der
        Realitaet steigt CO2 in einem Raum langsamer an, je naeher es einem
        Gleichgewicht kommt. Gut zum Diskutieren von Modellgrenzen!

        Args:
            grenzwert: CO2-Grenzwert in ppm (Standard: 1000)

        Returns:
            float: Minuten bis zum Grenzwert, 0 wenn schon erreicht,
                   None wenn der Wert nicht steigt oder zu wenige Werte vorliegen
        """
        anstieg = self.anstieg_ppm_pro_minute()
        if self._co2 >= grenzwert:
            return 0
        if anstieg is None or anstieg <= 0:
            return None
        return round((grenzwert - self._co2) / anstieg, 1)

    def verlauf_loeschen(self):
        """Loescht die gespeicherten Werte fuer anstieg_ppm_pro_minute()."""
        self._verlauf = []

    # ========================================================================
    # Didaktik: Umrechnungen
    # ========================================================================

    def co2_prozent(self, co2=None):
        """
        Rechnet ppm in Volumenprozent um (1 % = 10000 ppm).

        Args:
            co2: CO2 in ppm (Standard: None = aktueller Messwert)

        Returns:
            float: CO2-Anteil in Volumenprozent
        """
        if co2 is None:
            co2 = self.messen_co2()
        return round(co2 / 10000, 4)

    def co2_mg_pro_m3(self, co2=None, temperatur=None, luftdruck_hpa=1013.25):
        """
        Rechnet ppm in Milligramm CO2 pro Kubikmeter Luft um.

        Ideales Gasgesetz: In 1 m3 Luft sind n = p / (R * T) Mol Gas.
        Davon ist der Anteil ppm / 1000000 CO2 mit 44.01 g/mol.

        Args:
            co2: CO2 in ppm (Standard: None = aktueller Messwert)
            temperatur: Temperatur in Grad C (Standard: None = aktueller Messwert)
            luftdruck_hpa: Luftdruck in hPa (Standard: 1013.25)

        Returns:
            float: CO2-Konzentration in mg/m3
        """
        if co2 is None:
            co2 = self.messen_co2()
        if temperatur is None:
            temperatur = self.messen_temperatur()
        mol_pro_m3 = luftdruck_hpa * 100 / (self._R * (temperatur + 273.15))
        return round(co2 / 1000000 * mol_pro_m3 * self._M_CO2 * 1000, 1)

    def taupunkt(self, temperatur=None, feuchte=None):
        """
        Berechnet den Taupunkt mit der Magnus-Formel.

        Kuehlt Luft unter den Taupunkt ab, kondensiert Wasser (z. B. am Fenster).

        Args:
            temperatur: Temperatur in Grad C (Standard: None = aktueller Messwert)
            feuchte: relative Feuchte in % (Standard: None = aktueller Messwert)

        Returns:
            float: Taupunkt in Grad C
        """
        if temperatur is None:
            temperatur = self.messen_temperatur()
        if feuchte is None:
            feuchte = self.messen_feuchte()
        feuchte = max(feuchte, 0.1)     # ln(0) vermeiden
        a, b = self._MAGNUS_A, self._MAGNUS_B
        gamma = math.log(feuchte / 100) + a * temperatur / (b + temperatur)
        return round(b * gamma / (a - gamma), 1)

    def absolute_feuchte(self, temperatur=None, feuchte=None):
        """
        Berechnet, wie viel Gramm Wasserdampf in 1 m3 Luft sind.

        Args:
            temperatur: Temperatur in Grad C (Standard: None = aktueller Messwert)
            feuchte: relative Feuchte in % (Standard: None = aktueller Messwert)

        Returns:
            float: absolute Feuchte in g/m3
        """
        if temperatur is None:
            temperatur = self.messen_temperatur()
        if feuchte is None:
            feuchte = self.messen_feuchte()
        saettigung_hpa = self._MAGNUS_E0 * math.exp(
            self._MAGNUS_A * temperatur / (self._MAGNUS_B + temperatur))
        dampfdruck_hpa = feuchte / 100 * saettigung_hpa
        # 216.7 = 100 * molare Masse Wasser (18.02 g/mol) / R
        return round(216.7 * dampfdruck_hpa / (temperatur + 273.15), 2)


# Bisheriger Klassenname: Programme mit SCD30(i2c) laufen unveraendert weiter
SCD30 = SCD
