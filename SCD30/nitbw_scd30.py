"""
NIT Bibliothek: SCD30 - CO2-, Temperatur- und Feuchtemessung
Fuer ESP32 mit MicroPython

Version:    1.0.0
Autor:      Volker Rust / nitbw
Lizenz:     MIT (siehe LICENSE)
Erstellt:   2026-12

Steuert den Sensirion SCD30 (NDIR-CO2-Sensor) direkt mit den I2C-Befehlen
aus der Sensirion Interface Description, ohne Fremdbibliotheken.
Didaktische Funktionen machen Rohdaten, CRC-Pruefsumme und IEEE-754-Zahlen
sichtbar und liefern CO2-Ampel, Anstieg, Prognose und Umrechnungen.
"""

from time import sleep_ms, ticks_ms, ticks_diff
import math
import struct


# ============================================================================
# Befehle laut Sensirion SCD30 Interface Description (I2C)
# ============================================================================

_CMD_START = 0x0010         # Dauermessung starten (Argument: Luftdruck in mbar)
_CMD_STOP = 0x0104          # Dauermessung stoppen
_CMD_INTERVALL = 0x4600     # Messintervall setzen/lesen (2-1800 s)
_CMD_DATEN_BEREIT = 0x0202  # Liegt eine neue Messung vor? (1 = ja)
_CMD_MESSWERTE = 0x0300     # Messwerte lesen (18 Bytes)
_CMD_ASC = 0x5306           # Automatische Selbstkalibrierung an/aus
_CMD_FRC = 0x5204           # Kalibrierung mit Referenzwert (400-2000 ppm)
_CMD_TEMP_OFFSET = 0x5403   # Temperatur-Offset in 0.01 K
_CMD_HOEHE = 0x5102         # Hoehe ueber dem Meeresspiegel in m
_CMD_FIRMWARE = 0xD100      # Firmware-Version lesen
_CMD_RESET = 0xD304         # Neustart des Sensors

_WARTEZEIT_MS = 10          # Pause nach jedem Befehl (Datenblatt: > 3 ms)
_BOOT_MS = 2000             # Startzeit nach Einschalten/Reset (Datenblatt: < 2 s)
_VERLAUF_MAX = 60           # Anzahl gespeicherter CO2-Werte fuer den Trend


class SCD30:
    """
    Misst CO2-Konzentration, Temperatur und Luftfeuchte mit dem Sensirion SCD30.

    Unterstuetzte Hardware:
    - Sensirion SCD30 (NDIR-CO2-Sensor mit integriertem Temperatur-/Feuchtesensor)
    - SCD30-Breakout-Module (z. B. Seeed Grove, Adafruit, SparkFun), Adresse 0x61

    Schnittstelle: I2C (max. 100 kHz, empfohlen 50 kHz, mit Clock-Stretching)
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

    def __init__(self, i2c, addr=0x61, intervall_s=2, autostart=True):
        """
        Initialisiert den SCD30 und startet auf Wunsch die Dauermessung.

        Args:
            i2c: I2C-Objekt (machine.I2C oder machine.SoftI2C, max. 100 kHz)
            addr: I2C-Adresse (Standard: 0x61, fest im Sensor)
            intervall_s: Messintervall in Sekunden, 2-1800 (Standard: 2).
                         None laesst die im Sensor gespeicherte Einstellung.
            autostart: Dauermessung sofort starten (Standard: True)
        """
        self.i2c = i2c
        self.addr = addr
        self._co2 = None
        self._temperatur = None
        self._feuchte = None
        self._verlauf = []
        self._start_ms = None
        self._luftdruck = 0

        # Nach dem Einschalten braucht der Sensor bis zu 2 s -> mehrfach versuchen
        self._firmware = self._warte_auf_sensor()

        # Intervall nur schreiben, wenn noetig (wird im Flash des Sensors gespeichert)
        self._intervall_s = self._lesen_wort(_CMD_INTERVALL)
        if intervall_s is not None and intervall_s != self._intervall_s:
            self.set_intervall(intervall_s)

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

    def _schreiben(self, cmd, arg=None):
        """Sendet einen Befehl und wartet, bis der Sensor ihn verarbeitet hat."""
        self._befehl(cmd, arg)
        sleep_ms(_WARTEZEIT_MS)

    def _lesen_bytes(self, cmd, anzahl):
        """
        Sendet einen Lesebefehl und liest die Antwort.

        Der SCD30 kennt keinen 'Repeated Start'. Deshalb wird der Befehl in
        einer eigenen Transaktion gesendet und erst nach einer Pause gelesen.
        """
        self._befehl(cmd)
        sleep_ms(_WARTEZEIT_MS)
        return self.i2c.readfrom(self.addr, anzahl)

    def _pruefe_crc(self, roh):
        """Prueft jede Dreiergruppe (2 Datenbytes + 1 CRC-Byte)."""
        for i in range(0, len(roh), 3):
            if self.crc8(roh[i:i + 2]) != roh[i + 2]:
                raise OSError("SCD30: Pruefsummenfehler (CRC) - Uebertragung gestoert")

    def _lesen_wort(self, cmd):
        """Liest ein 16-Bit-Wort (mit CRC-Pruefung)."""
        roh = self._lesen_bytes(cmd, 3)
        self._pruefe_crc(roh)
        return (roh[0] << 8) | roh[1]

    def _warte_auf_sensor(self):
        """Wartet bis zu 2 s auf eine Antwort und liefert die Firmware-Version."""
        start = ticks_ms()
        while True:
            try:
                return self._lesen_wort(_CMD_FIRMWARE)
            except OSError:
                if ticks_diff(ticks_ms(), start) > _BOOT_MS:
                    raise RuntimeError(
                        "SCD30 nicht gefunden (Adresse 0x{:02X}). Verkabelung, "
                        "Pull-ups und I2C-Takt (max. 50 kHz) pruefen.".format(self.addr))
                sleep_ms(200)

    def _warte_auf_daten(self, timeout_ms=None):
        """Wartet, bis der Sensor eine neue Messung meldet."""
        if timeout_ms is None:
            timeout_ms = self._intervall_s * 1000 + 2000
        start = ticks_ms()
        while not self.daten_bereit():
            if ticks_diff(ticks_ms(), start) > timeout_ms:
                raise OSError("SCD30: keine neue Messung - laeuft die Dauermessung? "
                              "starten() aufrufen")
            sleep_ms(100)

    def _auswerten(self, roh):
        """Prueft die 18 Rohbytes, wandelt sie in Messwerte um und merkt sie sich."""
        self._pruefe_crc(roh)
        daten = bytearray()
        for i in range(0, 18, 3):
            daten.extend(roh[i:i + 2])
        co2, temperatur, feuchte = struct.unpack('>fff', daten)

        self._co2 = round(co2, 1)
        self._temperatur = round(temperatur, 2)
        self._feuchte = round(feuchte, 1)

        self._verlauf.append((ticks_ms(), co2))
        if len(self._verlauf) > _VERLAUF_MAX:
            self._verlauf.pop(0)
        return (self._co2, self._temperatur, self._feuchte)

    def _aktualisieren(self):
        """Liest eine neue Messung, falls vorhanden (beim ersten Mal: warten)."""
        if self._co2 is None or self.daten_bereit():
            self.messen()

    # ========================================================================
    # Grundmessungen
    # ========================================================================

    def daten_bereit(self):
        """
        Prueft, ob eine neue Messung abgeholt werden kann.

        Returns:
            bool: True wenn neue Messwerte vorliegen
        """
        return self._lesen_wort(_CMD_DATEN_BEREIT) == 1

    def messen(self, timeout_ms=None):
        """
        Wartet auf die naechste Messung und liest CO2, Temperatur und Feuchte.

        Der SCD30 misst selbststaendig im eingestellten Intervall (Standard 2 s).
        Diese Methode blockiert, bis eine neue Messung vorliegt.

        Args:
            timeout_ms: Maximale Wartezeit in ms (Standard: Intervall + 2 s)

        Returns:
            tuple: (co2_ppm, temperatur_c, feuchte_prozent)

        Raises:
            OSError: bei Uebertragungsfehler oder wenn keine Messung kommt
        """
        self._warte_auf_daten(timeout_ms)
        return self._auswerten(self._lesen_bytes(_CMD_MESSWERTE, 18))

    def messen_co2(self):
        """
        Liefert die aktuellste CO2-Konzentration.

        Liegt eine neue Messung vor, wird sie gelesen, sonst kommt der letzte
        Wert. So koennen messen_co2(), messen_temperatur() und messen_feuchte()
        direkt nacheinander aufgerufen werden, ohne jeweils 2 s zu warten.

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

    # ========================================================================
    # Messung steuern und Einstellungen
    # ========================================================================

    def starten(self, luftdruck_mbar=0):
        """
        Startet die Dauermessung (bleibt auch nach Stromausfall aktiv).

        Args:
            luftdruck_mbar: Luftdruck fuer die Druckkompensation in mbar (= hPa).
                            0 schaltet die Kompensation aus, sonst 700-1400.
        """
        luftdruck_mbar = int(round(luftdruck_mbar))
        if luftdruck_mbar != 0 and not 700 <= luftdruck_mbar <= 1400:
            raise ValueError("Luftdruck muss 0 (aus) oder 700-1400 mbar sein")
        self._schreiben(_CMD_START, luftdruck_mbar)
        self._luftdruck = luftdruck_mbar
        if self._start_ms is None:
            self._start_ms = ticks_ms()

    def stoppen(self):
        """Stoppt die Dauermessung (spart Strom, Sensor bleibt ansprechbar)."""
        self._schreiben(_CMD_STOP)
        self._start_ms = None

    def set_luftdruck(self, mbar):
        """
        Setzt den aktuellen Luftdruck fuer eine genauere CO2-Messung.

        Ideal mit einem BME280 oder BMP280 (Luftdruck in hPa = mbar).
        Der Befehl wird nur gesendet, wenn sich der Wert geaendert hat.
        Ein gesetzter Luftdruck hat Vorrang vor set_hoehe().

        Args:
            mbar: Luftdruck in mbar bzw. hPa (700-1400, 0 = aus)
        """
        if int(round(mbar)) != self._luftdruck:
            self.starten(mbar)

    def set_intervall(self, sekunden):
        """
        Setzt das Messintervall der Dauermessung.

        Die Einstellung wird im Flash des Sensors gespeichert. Nicht in einer
        Schleife aufrufen! Fuer kalibrieren() empfiehlt Sensirion 2 s.

        Args:
            sekunden: Intervall in Sekunden (2-1800)
        """
        sekunden = int(sekunden)
        if not 2 <= sekunden <= 1800:
            raise ValueError("Intervall muss zwischen 2 und 1800 s liegen")
        self._schreiben(_CMD_INTERVALL, sekunden)
        self._intervall_s = sekunden

    def lese_intervall(self):
        """
        Returns:
            int: eingestelltes Messintervall in Sekunden
        """
        self._intervall_s = self._lesen_wort(_CMD_INTERVALL)
        return self._intervall_s

    def set_hoehe(self, meter):
        """
        Setzt die Hoehe ueber dem Meeresspiegel fuer die CO2-Kompensation.

        Wird im Flash des Sensors gespeichert. Ist ein Luftdruck gesetzt
        (starten/set_luftdruck), ignoriert der Sensor die Hoehe.

        Args:
            meter: Hoehe ueber dem Meeresspiegel in m (z. B. 110)
        """
        meter = int(meter)
        if not 0 <= meter <= 65535:
            raise ValueError("Hoehe muss zwischen 0 und 65535 m liegen")
        self._schreiben(_CMD_HOEHE, meter)

    def lese_hoehe(self):
        """
        Returns:
            int: eingestellte Hoehe ueber dem Meeresspiegel in m
        """
        return self._lesen_wort(_CMD_HOEHE)

    def set_temperatur_offset(self, kelvin):
        """
        Setzt den Temperatur-Offset gegen die Eigenerwaermung des Sensors.

        Der Sensor zieht den Offset von seiner Temperatur ab und korrigiert
        damit auch die Luftfeuchte. Nur positive Werte sind moeglich.
        Wird im Flash des Sensors gespeichert. Bequemer: kalibrieren_temperatur().

        Args:
            kelvin: Offset in K (z. B. 1.5 = Anzeige wird 1.5 Grad kuehler)
        """
        if kelvin < 0:
            raise ValueError("Temperatur-Offset kann nicht negativ sein")
        wert = int(round(kelvin * 100))
        if wert > 65535:
            raise ValueError("Temperatur-Offset zu gross")
        self._schreiben(_CMD_TEMP_OFFSET, wert)

    def lese_temperatur_offset(self):
        """
        Returns:
            float: eingestellter Temperatur-Offset in K
        """
        return self._lesen_wort(_CMD_TEMP_OFFSET) / 100

    def set_auto_kalibrierung(self, an):
        """
        Schaltet die automatische Selbstkalibrierung (ASC) ein oder aus.

        Die ASC nimmt an, dass der Sensor taeglich mindestens 1 Stunde
        Frischluft (ca. 420 ppm) sieht. Die erste Kalibrierung dauert
        mindestens 7 Tage ohne Stromunterbrechung. In Raeumen, die nie
        richtig gelueftet werden, besser ausschalten und kalibrieren() nutzen.

        Args:
            an: True = ein, False = aus (Werkseinstellung: aus)
        """
        self._schreiben(_CMD_ASC, 1 if an else 0)

    def lese_auto_kalibrierung(self):
        """
        Returns:
            bool: True wenn die automatische Selbstkalibrierung aktiv ist
        """
        return self._lesen_wort(_CMD_ASC) == 1

    def lese_kalibrierwert(self):
        """
        Liest den zuletzt mit kalibrieren() gesetzten Referenzwert.

        Nach einem Stromausfall liefert der Sensor wieder 400 ppm, die
        Kalibrierung selbst bleibt aber erhalten.

        Returns:
            int: Referenzwert in ppm
        """
        return self._lesen_wort(_CMD_FRC)

    def firmware_version(self):
        """
        Returns:
            str: Firmware-Version des Sensors, z. B. '3.66'
        """
        return "{}.{}".format(self._firmware >> 8, self._firmware & 0xFF)

    def reset(self):
        """
        Startet den Sensor neu (wie Aus- und Einschalten) und wartet 2 s.

        Gespeicherte Einstellungen und die laufende Dauermessung bleiben
        erhalten, eine Luftdruck-Kompensation muss neu gesetzt werden.
        """
        self._befehl(_CMD_RESET)
        sleep_ms(_BOOT_MS)
        self._luftdruck = 0
        self._start_ms = ticks_ms()

    def zeige_einstellungen(self):
        """Gibt alle Einstellungen des Sensors uebersichtlich aus."""
        print("=== SCD30 Einstellungen ===")
        print("Firmware:             {}".format(self.firmware_version()))
        print("Messintervall:        {} s".format(self.lese_intervall()))
        print("Auto-Kalibrierung:    {}".format("an" if self.lese_auto_kalibrierung() else "aus"))
        print("Kalibrierwert (FRC):  {} ppm".format(self.lese_kalibrierwert()))
        print("Temperatur-Offset:    {:.2f} K".format(self.lese_temperatur_offset()))
        print("Hoehe ueber NN:       {} m".format(self.lese_hoehe()))
        if self._luftdruck:
            print("Luftdruck-Komp.:      {} mbar".format(self._luftdruck))
        else:
            print("Luftdruck-Komp.:      aus")

    # ========================================================================
    # Kalibrierung
    # ========================================================================

    def kalibrieren(self, referenz_ppm=420, einlaufzeit_s=120):
        """
        Kalibriert den CO2-Wert auf eine bekannte Konzentration (FRC).

        Aufbau: Sensor ins Freie oder an ein weit offenes Fenster stellen
        (Aussenluft heute ca. 420-430 ppm) und nicht anhauchen.
        Sensirion empfiehlt vorher mindestens 2 Minuten Dauermessung mit
        2 s Intervall. Die Methode wartet deshalb bei Bedarf und zeigt dabei
        die Messwerte an. Die Kalibrierung bleibt auch nach Stromausfall.

        Args:
            referenz_ppm: tatsaechliche CO2-Konzentration in ppm (400-2000)
            einlaufzeit_s: Mindestlaufzeit vor der Kalibrierung in s (Standard: 120)

        Returns:
            float: Korrektur in ppm (Referenz minus vorher gemessener Wert)
        """
        referenz_ppm = int(referenz_ppm)
        if not 400 <= referenz_ppm <= 2000:
            raise ValueError("Referenzwert muss zwischen 400 und 2000 ppm liegen")
        if self._intervall_s != 2:
            print("Hinweis: Sensirion empfiehlt fuer die Kalibrierung 2 s Messintervall.")
        if self._start_ms is None:
            self.starten(self._luftdruck)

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
        self._schreiben(_CMD_FRC, referenz_ppm)
        korrektur = round(referenz_ppm - vorher, 1)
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
    # Didaktik: Rohdaten, Pruefsumme und Gleitkommazahlen sichtbar machen
    # ========================================================================

    @staticmethod
    def crc8(daten):
        """
        Berechnet die CRC-8-Pruefsumme nach Sensirion.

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

    def lese_rohdaten(self, timeout_ms=None):
        """
        Wartet auf die naechste Messung und liefert die 18 Bytes, wie sie
        ueber den I2C-Bus kommen (jeweils 2 Datenbytes + 1 CRC-Byte).

        Die Messwerte werden zusaetzlich ausgewertet und gemerkt.

        Args:
            timeout_ms: Maximale Wartezeit in ms (Standard: Intervall + 2 s)

        Returns:
            bytes: 18 Rohbytes
        """
        self._warte_auf_daten(timeout_ms)
        roh = bytes(self._lesen_bytes(_CMD_MESSWERTE, 18))
        try:
            self._auswerten(roh)
        except OSError:
            pass    # CRC-Fehler: Rohdaten trotzdem zurueckgeben (zum Untersuchen)
        return roh

    def erklaere_messung(self, rohdaten=None):
        """
        Zeigt Schritt fuer Schritt, wie aus 18 Bytes die Messwerte werden:
        Pruefsummen, 32-Bit-Zahlen und IEEE-754-Gleitkommazahlen.

        Args:
            rohdaten: 18 Bytes (Standard: None = neue Messung vom Sensor)

        Returns:
            tuple: (co2_ppm, temperatur_c, feuchte_prozent) oder None bei CRC-Fehler
        """
        if rohdaten is None:
            rohdaten = self.lese_rohdaten()
        namen = ("CO2", "Temperatur", "Feuchte")

        print("=== Schritt 1: Rohdaten vom Sensor (18 Bytes) ===")
        print("Nach je 2 Datenbytes folgt 1 Pruefsummen-Byte (CRC).")
        alles_ok = True
        for i in range(0, 18, 3):
            crc = self.crc8(rohdaten[i:i + 2])
            ok = crc == rohdaten[i + 2]
            alles_ok = alles_ok and ok
            teil = "Teil 1" if i % 6 == 0 else "Teil 2"
            print("  {:<10} {}: {:02X} {:02X} | CRC {:02X}, berechnet {:02X} -> {}".format(
                namen[i // 6], teil, rohdaten[i], rohdaten[i + 1], rohdaten[i + 2],
                crc, "ok" if ok else "FEHLER"))
        if not alles_ok:
            print("Pruefsumme falsch: Die Daten wurden bei der Uebertragung verfaelscht!")
            return None

        print()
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
