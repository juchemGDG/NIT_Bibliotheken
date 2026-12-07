# NIT Bibliothek: SCD30

## Beschreibung

Diese Bibliothek misst mit dem Sensirion SCD30 die CO2-Konzentration, die Temperatur
und die relative Luftfeuchte am ESP32. Sie steuert den Sensor direkt mit den I2C-Befehlen
aus dem Sensirion-Datenblatt, ohne Fremdbibliotheken. Didaktische Funktionen zeigen,
was auf dem I2C-Bus passiert (Rohbytes, CRC-Pruefsumme, IEEE-754-Gleitkommazahlen),
und machen den Sensor zur CO2-Ampel mit Trend, Prognose und physikalischen Umrechnungen.

## Features

Messen:

- CO2 in ppm, Temperatur in °C und relative Luftfeuchte in %
- `messen()` wartet automatisch auf die naechste Messung (kein `sleep` noetig)
- Einzelwerte `messen_co2()`, `messen_temperatur()`, `messen_feuchte()` ohne Wartezeit hintereinander
- Messreihen im CSV-Format fuer Experimente und Diagramme (`messreihe`)

Einstellungen und Kalibrierung:

- Messintervall 2-1800 s, Start/Stopp der Dauermessung
- Luftdruck-Kompensation (z. B. mit BME280) oder Hoehenkompensation
- CO2-Kalibrierung an Frischluft mit Einlaufzeit und Ergebnisanzeige (`kalibrieren`)
- Temperaturabgleich mit Referenzthermometer (`kalibrieren_temperatur`)
- Automatische Selbstkalibrierung (ASC) ein/aus
- Alle Einstellungen auf einen Blick (`zeige_einstellungen`)

Didaktik: Datenuebertragung verstehen:

- **lese_rohdaten()**: die 18 Bytes, wie sie ueber den I2C-Bus kommen
- **erklaere_messung()**: Rohbytes -> Pruefsumme -> 32-Bit-Zahl -> Gleitkommazahl
- **erklaere_crc()**: CRC-8-Berechnung Bit fuer Bit (Beispiel aus dem Datenblatt)
- **erklaere_float()**: IEEE-754-Zahl in Vorzeichen, Exponent und Mantisse zerlegen

Didaktik: Luftqualitaet bewerten:

- **ampel()**: CO2-Ampel nach den Leitwerten des Umweltbundesamts (gruen / gelb / rot)
- **lueftungsempfehlung()**: passender Text zur Ampel
- **anstieg_ppm_pro_minute()**: Anstieg per linearer Regression
- **minuten_bis(grenzwert)**: Prognose, wann gelueftet werden muss (lineares Modell)

Didaktik: Umrechnungen:

- **co2_prozent()**: ppm in Volumenprozent
- **co2_mg_pro_m3()**: ppm in mg/m³ (ideales Gasgesetz)
- **taupunkt()**: Taupunkt nach der Magnus-Formel
- **absolute_feuchte()**: Wasserdampf in g/m³

## Hardware

### Sensirion SCD30

Der SCD30 misst CO2 nach dem **NDIR-Prinzip** (nichtdispersive Infrarot-Absorption):
Eine Lampe schickt Infrarotlicht durch eine Messkammer, CO2 absorbiert Licht der
Wellenlaenge 4,26 µm. Je mehr CO2, desto weniger Licht kommt am Detektor an.
Temperatur und Feuchte misst ein zusaetzlicher Sensor auf der Platine.

| Eigenschaft | Wert |
|---|---|
| CO2-Messbereich | 400-10 000 ppm |
| CO2-Genauigkeit | ±(30 ppm + 3 % vom Messwert) |
| Versorgung | 3,3-5,5 V (empfohlen: 3,3 V) |
| Stromaufnahme | ca. 19 mA im Mittel (2 s Intervall), Spitzen bis 75 mA |
| Schnittstelle | I2C, Adresse **0x61** (fest), max. 100 kHz, empfohlen **50 kHz** |
| Startzeit | < 2 s nach dem Einschalten |

### Besonderheiten der I2C-Schnittstelle

- **Clock-Stretching:** Der SCD30 haelt beim Antworten die Taktleitung bis zu 30 ms
  fest, einmal am Tag sogar bis zu 150 ms. Deshalb in den Beispielen `SoftI2C` mit
  `timeout=200000` (200 ms).
- **Kein Repeated Start:** Die Bibliothek sendet Befehl und Lesezugriff deshalb als
  getrennte Transaktionen.
- **Pruefsumme:** Nach je 2 Datenbytes folgt ein CRC-8-Byte. Die Bibliothek prueft
  jede Antwort.
- **Flash-Speicher:** Messintervall, Hoehe, Temperatur-Offset, ASC und der Zustand
  "Dauermessung laeuft" bleiben auch ohne Strom gespeichert.

### Pins des SCD30

| Pin | Name | Funktion |
|---|---|---|
| 1 | VDD | Versorgung 3,3-5,5 V |
| 2 | GND | Masse |
| 3 | TX/SCL | I2C-Takt |
| 4 | RX/SDA | I2C-Daten |
| 5 | RDY | "Daten bereit" (wird nicht benoetigt) |
| 6 | PWM | PWM-Ausgang (nicht anschliessen) |
| 7 | SEL | Schnittstellenwahl: offen oder GND = I2C |

## Anschluss

```text
SCD30              ESP32
VDD        -----> 3.3V
GND        -----> GND
TX/SCL     -----> GPIO 22 (SCL)
RX/SDA     -----> GPIO 21 (SDA)
SEL        -----  offen lassen oder an GND
RDY, PWM   -----  nicht anschliessen
```

**Wichtig:**

- Den SCD30 mit **3,3 V** versorgen (Empfehlung von Sensirion). So liegen auch die
  I2C-Leitungen sicher auf 3,3-V-Pegel.
- **SEL nie an VDD**, sonst startet der Sensor im Modbus-Modus und antwortet nicht auf I2C.
- Viele Breakout-Module haben Pull-up-Widerstaende. Beim nackten SCD30 je 4,7 kOhm
  von SDA und SCL nach 3,3 V ergaenzen.
- Weitere I2C-Sensoren (z. B. BME280, OLED) koennen am selben Bus haengen. Der ganze
  Bus laeuft dann mit 50 kHz.

## Installation

Datei `nitbw_scd30.py` auf den ESP32 kopieren (z. B. nach `/lib` oder `/`).

Anschliessend kann die Bibliothek importiert werden:

```python
from nitbw_scd30 import SCD30
```

## Schnellstart

```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD30

# 50 kHz und 200 ms Timeout fuer das Clock-Stretching des SCD30
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD30(i2c)

while True:
    co2, temperatur, feuchte = sensor.messen()   # wartet auf die naechste Messung
    print("CO2: {:.0f} ppm  Temperatur: {:.1f} C  Feuchte: {:.1f} %  -> {}".format(
        co2, temperatur, feuchte, sensor.ampel(co2)))
```

## API-Referenz

### Konstruktor

```python
SCD30(i2c, addr=0x61, intervall_s=2, autostart=True)
```

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `i2c` | I2C / SoftI2C | - | Fertiges I2C-Objekt (max. 100 kHz, empfohlen 50 kHz) |
| `addr` | int | 0x61 | I2C-Adresse (beim SCD30 fest) |
| `intervall_s` | int / None | 2 | Messintervall 2-1800 s; `None` laesst die gespeicherte Einstellung |
| `autostart` | bool | True | Dauermessung sofort starten |

Der Konstruktor wartet bis zu 2 s auf den Sensor und meldet `RuntimeError`, wenn er
nicht antwortet. Das Intervall wird nur geschrieben, wenn es sich aendert.

### Methoden

#### Grundmessungen

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `messen(timeout_ms=None)` | tuple | `(co2_ppm, temperatur_c, feuchte_prozent)`, wartet auf neue Messung |
| `messen_co2()` | float | Aktuellster CO2-Wert in ppm (neu, falls vorhanden, sonst letzter Wert) |
| `messen_temperatur()` | float | Aktuellste Temperatur in °C |
| `messen_feuchte()` | float | Aktuellste relative Luftfeuchte in % |
| `daten_bereit()` | bool | True, wenn eine neue Messung abgeholt werden kann |
| `messreihe(n=10, pause_s=0, ausgabe=True)` | list | Liste von `(zeit_s, co2, temperatur, feuchte)`, Ausgabe als CSV |

#### Messung steuern und Einstellungen

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `starten(luftdruck_mbar=0)` | - | Dauermessung starten, optional mit Luftdruck (700-1400 mbar, 0 = aus) |
| `stoppen()` | - | Dauermessung stoppen |
| `set_luftdruck(mbar)` | - | Luftdruck-Kompensation setzen (sendet nur bei Aenderung) |
| `set_intervall(sekunden)` | - | Messintervall 2-1800 s (Flash) |
| `lese_intervall()` | int | Eingestelltes Messintervall in s |
| `set_hoehe(meter)` | - | Hoehe ueber dem Meeresspiegel (Flash, ignoriert bei gesetztem Luftdruck) |
| `lese_hoehe()` | int | Eingestellte Hoehe in m |
| `set_temperatur_offset(kelvin)` | - | Offset gegen Eigenerwaermung, nur ≥ 0 (Flash) |
| `lese_temperatur_offset()` | float | Eingestellter Offset in K |
| `set_auto_kalibrierung(an)` | - | Automatische Selbstkalibrierung (ASC) ein/aus (Flash) |
| `lese_auto_kalibrierung()` | bool | True, wenn ASC aktiv |
| `lese_kalibrierwert()` | int | Zuletzt gesetzter Referenzwert (nach Stromausfall 400) |
| `firmware_version()` | str | Firmware des Sensors, z. B. `'3.66'` |
| `reset()` | - | Neustart des Sensors (wartet 2 s) |
| `zeige_einstellungen()` | - | Alle Einstellungen ausgeben |

#### Kalibrierung

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `kalibrieren(referenz_ppm=420, einlaufzeit_s=120)` | float | CO2 auf Referenzwert (400-2000 ppm) kalibrieren, Rueckgabe: Korrektur in ppm |
| `kalibrieren_temperatur(referenz_c)` | float | Temperatur-Offset aus Referenzthermometer berechnen und setzen |

#### Didaktik: Datenuebertragung

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `lese_rohdaten(timeout_ms=None)` | bytes | 18 Rohbytes der naechsten Messung (2 Datenbytes + 1 CRC, je 6-mal) |
| `erklaere_messung(rohdaten=None)` | tuple / None | Erklaert die Umrechnung Schritt fuer Schritt, `None` bei CRC-Fehler |
| `crc8(daten)` | int | CRC-8 nach Sensirion (Polynom 0x31, Startwert 0xFF) |
| `erklaere_crc(daten=0xBEEF)` | int | CRC-Berechnung Bit fuer Bit ausgeben |
| `erklaere_float(bits)` | float | IEEE-754-Zahl zerlegen, z. B. `0x43C80000` -> 400.0 |

`crc8`, `erklaere_crc` und `erklaere_float` funktionieren auch ohne Sensor,
z. B. `SCD30.erklaere_float(0x43C80000)`.

#### Didaktik: Luftqualitaet

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `ampel(co2=None, gelb_ab=1000, rot_ab=2000)` | str | `'gruen'`, `'gelb'` oder `'rot'` |
| `lueftungsempfehlung(co2=None)` | str | Empfehlungstext passend zur Ampel |
| `anstieg_ppm_pro_minute(min_punkte=5)` | float / None | Steigung der Ausgleichsgeraden ueber die letzten 60 Messwerte |
| `minuten_bis(grenzwert=1000)` | float / None | Minuten bis zum Grenzwert (0 = erreicht, None = steigt nicht) |
| `verlauf_loeschen()` | - | Gespeicherte Werte fuer den Anstieg loeschen |

Konstanten: `SCD30.GRENZE_GELB = 1000`, `SCD30.GRENZE_ROT = 2000` (ppm, Umweltbundesamt).

#### Didaktik: Umrechnungen

Ohne Argumente verwenden alle Umrechnungen die aktuellen Messwerte.

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `co2_prozent(co2=None)` | float | Volumenprozent (1 % = 10 000 ppm) |
| `co2_mg_pro_m3(co2=None, temperatur=None, luftdruck_hpa=1013.25)` | float | Massenkonzentration in mg/m³ |
| `taupunkt(temperatur=None, feuchte=None)` | float | Taupunkt in °C (Magnus-Formel) |
| `absolute_feuchte(temperatur=None, feuchte=None)` | float | Wasserdampf in g/m³ |

## Beispiele

- `beispiel_scd30.py`: Grundmessung von CO2, Temperatur und Feuchte
- `beispiel_scd30_ampel.py`: Lueftungsampel mit drei LEDs, Anstieg und Prognose
- `beispiel_scd30_erklaerung.py`: Rohbytes, CRC und IEEE 754 Schritt fuer Schritt, auch mit gestoerter Uebertragung
- `beispiel_scd30_kalibrierung.py`: Kalibrierung an Frischluft und Temperaturabgleich
- `beispiel_scd30_photosynthese.py`: Messreihe fuer ein Photosynthese-Experiment mit CSV-Datei

### Zusatzbeispiele

1. Luftdruck-Kompensation mit BME280 am selben Bus:
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD30
from nitbw_bme280 import BME280

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD30(i2c)
bme = BME280(i2c)

while True:
    _, druck, _ = bme.read_all()
    sensor.set_luftdruck(druck)          # sendet nur, wenn sich der Wert aendert
    print("CO2: {:.0f} ppm bei {:.0f} hPa".format(sensor.messen()[0], druck))
```

2. Atemluft-Experiment: Wie schnell steigt CO2?
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD30

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD30(i2c)

print("Jetzt 30 s lang vorsichtig in Richtung Sensor ausatmen ...")
sensor.verlauf_loeschen()
for _ in range(15):                       # 15 Messungen = 30 s
    print("{:.0f} ppm".format(sensor.messen()[0]))
print("Anstieg: {:+.0f} ppm/min".format(sensor.anstieg_ppm_pro_minute()))
```

3. Umrechnungen: Was bedeuten die Zahlen?
```python
co2, temperatur, feuchte = sensor.messen()
print("{:.0f} ppm = {:.3f} %".format(co2, sensor.co2_prozent(co2)))
print("         = {:.0f} mg CO2 pro m3 Luft".format(sensor.co2_mg_pro_m3()))
print("Taupunkt:         {:.1f} C".format(sensor.taupunkt()))
print("Absolute Feuchte: {:.1f} g/m3".format(sensor.absolute_feuchte()))
```

4. CO2-Ampel auf dem OLED-Display:
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD30
from nitbw_oled import OLED

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD30(i2c)
oled = OLED(i2c, chip='ssd1306')

while True:
    co2, temperatur, feuchte = sensor.messen()
    oled.clear()
    oled.print("CO2 {:.0f} ppm".format(co2), 0, 0)
    oled.print("{:.1f} C  {:.0f} %".format(temperatur, feuchte), 0, 16)
    oled.print(sensor.lueftungsempfehlung(co2), 0, 32)
    oled.show()
```

5. Pruefsumme selbst nachrechnen (ohne Sensor):
```python
from nitbw_scd30 import SCD30

print(hex(SCD30.crc8(bytes([0xBE, 0xEF]))))   # 0x92 laut Datenblatt
SCD30.erklaere_float(0x43C80000)              # 400 ppm laut Datenblatt
```

6. Langsame Messreihe ueber eine Schulstunde:
```python
sensor.set_intervall(30)                  # nur einmal setzen (Flash-Speicher!)
werte = sensor.messreihe(n=90)            # 90 x 30 s = 45 min, CSV-Ausgabe
```

### Fehlersuche

- **`RuntimeError: SCD30 nicht gefunden`**: Verkabelung pruefen (SDA/SCL vertauscht?).
  SEL darf nicht an VDD liegen. Mit `i2c.scan()` pruefen, ob die Adresse 97 (0x61) auftaucht.
- **`OSError: [Errno 116] ETIMEDOUT`**: Der Sensor haelt den Takt laenger fest als erlaubt
  (Clock-Stretching). `SoftI2C(..., freq=50000, timeout=200000)` verwenden. Der
  Hardware-I2C (`I2C(0, ...)`) kommt damit nicht immer zurecht.
- **`OSError: ... Pruefsummenfehler (CRC)`**: Die Uebertragung ist gestoert. Kabel kurz
  halten (unter 30 cm), Takt senken, Pull-ups pruefen.
- **`OSError: keine neue Messung`**: Die Dauermessung ist gestoppt. `sensor.starten()` aufrufen.
- **CO2-Werte zu hoch oder zu niedrig**: `kalibrieren()` an Frischluft ausfuehren.
  Die ersten Minuten nach dem Einschalten sind die Werte noch ungenau.
- **Temperatur zu hoch**: Der Sensor erwaermt sich selbst. Nach 10 Minuten Laufzeit
  `kalibrieren_temperatur(referenz_c)` mit einem genauen Thermometer ausfuehren.
- **Werte steigen beim Anhauchen sehr stark an**: normal. Ausgeatmete Luft enthaelt
  ca. 4 % CO2 (= 40 000 ppm). Ueber 10 000 ppm ist die Genauigkeit nicht mehr garantiert.
- **Automatische Selbstkalibrierung (ASC)**: nur einschalten, wenn der Sensor jeden Tag
  mindestens 1 Stunde Frischluft sieht. Sonst kalibriert er sich auf falsche Werte.
- **Flash-Speicher schonen**: `set_intervall`, `set_hoehe`, `set_temperatur_offset` und
  `set_auto_kalibrierung` nicht in einer Schleife aufrufen.

## Lizenz

MIT-Lizenz, siehe zentrale Datei `LICENSE` im Repository-Root.
