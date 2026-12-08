# NIT Bibliothek: SCD30 / SCD4x

## Beschreibung

Diese Bibliothek misst mit den Sensirion-CO2-Sensoren **SCD30** und **SCD40/SCD41** die
CO2-Konzentration, die Temperatur und die relative Luftfeuchte am ESP32. Sie steuert die
Sensoren direkt mit den I2C-Befehlen aus den Sensirion-Datenblaettern, ohne Fremdbibliotheken.
Der Sensortyp wird wie beim OLED-Display mit einem Parameter gewaehlt (`chip='scd30'` oder
`chip='scd41'`), alle Programme funktionieren dann mit beiden Sensoren. Didaktische Funktionen
zeigen, was auf dem I2C-Bus passiert (Rohbytes, CRC-Pruefsumme, Gleitkomma- und Ganzzahlen),
und machen den Sensor zur CO2-Ampel mit Trend, Prognose und physikalischen Umrechnungen.

## Features

Messen:

- CO2 in ppm, Temperatur in °C und relative Luftfeuchte in %
- Ein Programm fuer SCD30, SCD40 und SCD41: nur `chip=` aendern
- `messen()` wartet automatisch auf die naechste Messung (kein `sleep` noetig)
- Einzelwerte `messen_co2()`, `messen_temperatur()`, `messen_feuchte()` ohne Wartezeit hintereinander
- Messreihen im CSV-Format fuer Experiment und Diagramm (`messreihe`)
- SCD41: stromsparende Einzelmessung auf Abruf (`einzelmessung`), auch nur Temperatur/Feuchte in 50 ms

Einstellungen und Kalibrierung:

- Messintervall (SCD30: 2-1800 s, SCD4x: 5 s oder stromsparend 30 s), Start/Stopp
- Luftdruck-Kompensation (z. B. mit BME280) oder Hoehenkompensation
- CO2-Kalibrierung an Frischluft mit Einlaufzeit und Ergebnisanzeige (`kalibrieren`)
- Temperaturabgleich mit Referenzthermometer (`kalibrieren_temperatur`)
- Automatische Selbstkalibrierung (ASC) ein/aus
- Alle Einstellungen auf einen Blick (`zeige_einstellungen`)
- SCD4x: Selbsttest und Seriennummer

Didaktik: Datenuebertragung verstehen:

- **lese_rohdaten()**: die Bytes, wie sie ueber den I2C-Bus kommen (SCD30: 18, SCD4x: 9)
- **erklaere_messung()**: Rohbytes -> Pruefsumme -> Zahl -> Messwert, erkennt das Format automatisch
- **erklaere_crc()**: CRC-8-Berechnung Bit fuer Bit (Beispiel aus dem Datenblatt)
- **erklaere_float()**: IEEE-754-Zahl des SCD30 in Vorzeichen, Exponent und Mantisse zerlegen
- **erklaere_umrechnung()**: 16-Bit-Rohwerte des SCD4x in °C und % umrechnen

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

### Vergleich der Sensoren

| Eigenschaft | SCD30 | SCD41 | SCD40 |
|---|---|---|---|
| `chip=` | `'scd30'` | `'scd41'` | `'scd40'` |
| Messprinzip | NDIR (Infrarot-Absorption) | photoakustisch | photoakustisch |
| CO2-Messbereich (spezifiziert) | 400-10 000 ppm | 400-5000 ppm | 400-2000 ppm |
| CO2-Genauigkeit | ±(30 ppm + 3 %) | ±(40 ppm + 5 %) | ±(50 ppm + 5 %) |
| I2C-Adresse | **0x61** | **0x62** | **0x62** |
| I2C-Takt | max. 100 kHz, Clock-Stretching | max. 400 kHz | max. 400 kHz |
| Messintervall | 2-1800 s einstellbar | 5 s oder 30 s | 5 s oder 30 s |
| Einzelmessung | nein | ja | nein |
| Datenformat | 3 × 32-Bit-Gleitkommazahl (18 Bytes) | 3 × 16-Bit-Ganzzahl (9 Bytes) | wie SCD41 |
| Versorgung | 3,3-5,5 V | 2,4-5,5 V | 2,4-5,5 V |
| Groesse | 35 × 23 × 7 mm | 10 × 10 × 6,5 mm | 10 × 10 × 6,5 mm |

### Sensirion SCD30

Der SCD30 misst CO2 nach dem **NDIR-Prinzip** (nichtdispersive Infrarot-Absorption):
Eine Lampe schickt Infrarotlicht durch eine Messkammer, CO2 absorbiert Licht der
Wellenlaenge 4,26 µm. Je mehr CO2, desto weniger Licht kommt am Detektor an.
Temperatur und Feuchte misst ein zusaetzlicher Sensor auf der Platine.

- **Clock-Stretching:** Der SCD30 haelt beim Antworten die Taktleitung bis zu 30 ms
  fest, einmal am Tag sogar bis zu 150 ms. Deshalb in den Beispielen `SoftI2C` mit
  `timeout=200000` (200 ms).
- **Flash-Speicher:** Messintervall, Hoehe, Temperatur-Offset, ASC und der Zustand
  "Dauermessung laeuft" bleiben auch ohne Strom gespeichert.

Pins des SCD30:

| Pin | Name | Funktion |
|---|---|---|
| 1 | VDD | Versorgung 3,3-5,5 V |
| 2 | GND | Masse |
| 3 | TX/SCL | I2C-Takt |
| 4 | RX/SDA | I2C-Daten |
| 5 | RDY | "Daten bereit" (wird nicht benoetigt) |
| 6 | PWM | PWM-Ausgang (nicht anschliessen) |
| 7 | SEL | Schnittstellenwahl: offen oder GND = I2C |

### Sensirion SCD40 / SCD41

Der SCD4x misst CO2 **photoakustisch**: Eine Infrarotquelle wird gepulst, CO2 nimmt
die Energie auf und erwaermt sich dabei kurz. Die Luft dehnt sich im Takt aus und erzeugt
Schallwellen, die ein winziges Mikrofon misst. Je mehr CO2, desto lauter. So wird der
Sensor viel kleiner als ein NDIR-Sensor.

- **Kein Clock-Stretching:** Der normale Hardware-I2C funktioniert auch. Mit den
  SCD30-Einstellungen (`SoftI2C`, 50 kHz) laeuft er ebenfalls.
- **Einstellungen nur im Leerlauf:** Waehrend der Dauermessung nimmt der SCD4x nur
  Messwerte, Luftdruck und Stopp an. Die Bibliothek unterbricht die Messung bei Bedarf
  automatisch (dauert 0,5 s, danach kommt die naechste Messung nach 5 s).
- **EEPROM:** Hoehe, Temperatur-Offset und ASC speichert die Bibliothek automatisch,
  aber nur, wenn sich der Wert aendert (laut Datenblatt mind. 2000 Schreibvorgaenge).
- **Nach jedem Einschalten** ist der SCD4x im Leerlauf. Der Konstruktor startet die
  Messung (`autostart=True`) und stoppt vorher eine noch laufende (z. B. nach einem
  Neustart des ESP32 ohne Stromunterbrechung am Sensor).

Pins typischer SCD4x-Breakout-Module: VCC (VIN), GND, SCL, SDA.

## Anschluss

```text
SCD30              ESP32              SCD41-Modul        ESP32
VDD        -----> 3.3V                VCC        -----> 3.3V
GND        -----> GND                 GND        -----> GND
TX/SCL     -----> GPIO 22 (SCL)       SCL        -----> GPIO 22 (SCL)
RX/SDA     -----> GPIO 21 (SDA)       SDA        -----> GPIO 21 (SDA)
SEL        -----  offen lassen oder an GND
RDY, PWM   -----  nicht anschliessen
```

**Wichtig:**

- Die Sensoren mit **3,3 V** versorgen. So liegen auch die I2C-Leitungen sicher auf 3,3-V-Pegel.
- **SCD30: SEL nie an VDD**, sonst startet der Sensor im Modbus-Modus und antwortet nicht auf I2C.
- Viele Breakout-Module haben Pull-up-Widerstaende. Beim nackten Sensor je 4,7 kOhm
  von SDA und SCL nach 3,3 V ergaenzen.
- Weitere I2C-Sensoren (z. B. BME280, OLED) koennen am selben Bus haengen. Mit SCD30 laeuft
  der ganze Bus dann mit 50 kHz.
- SCD30 und SCD41 haben verschiedene Adressen und koennen sogar gleichzeitig am selben Bus
  haengen, z. B. fuer einen Vergleich der Messprinzipien.

## Installation

Datei `nitbw_scd30.py` auf den ESP32 kopieren (z. B. nach `/lib` oder `/`).
Die Datei enthaelt die Unterstuetzung fuer alle Sensoren.

Anschliessend kann die Bibliothek importiert werden:

```python
from nitbw_scd30 import SCD
```

Bestehende Programme mit `from nitbw_scd30 import SCD30` und `SCD30(i2c)` laufen
unveraendert weiter (`SCD30` ist ein anderer Name fuer `SCD`).

## Schnellstart

```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD

# 50 kHz und 200 ms Timeout fuer das Clock-Stretching des SCD30 (passt auch fuer den SCD41)
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip='scd41')       # oder chip='scd30'

while True:
    co2, temperatur, feuchte = sensor.messen()   # wartet auf die naechste Messung
    print("CO2: {:.0f} ppm  Temperatur: {:.1f} C  Feuchte: {:.1f} %  -> {}".format(
        co2, temperatur, feuchte, sensor.ampel(co2)))
```

## API-Referenz

### Konstruktor

```python
SCD(i2c, chip='scd30', addr=None, intervall_s=2, autostart=True)
```

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `i2c` | I2C / SoftI2C | - | Fertiges I2C-Objekt (mit SCD30 max. 100 kHz, empfohlen 50 kHz) |
| `chip` | str | `'scd30'` | Sensortyp: `'scd30'`, `'scd40'` oder `'scd41'` |
| `addr` | int / None | None | I2C-Adresse, `None` = 0x61 (SCD30) bzw. 0x62 (SCD4x) |
| `intervall_s` | int / None | 2 | SCD30: 2-1800 s, `None` laesst die gespeicherte Einstellung. SCD4x: unter 30 bzw. `None` = 5 s, 30 = stromsparend |
| `autostart` | bool | True | Dauermessung sofort starten |

Der Konstruktor wartet bis zu 2 s auf den Sensor und meldet `RuntimeError`, wenn er
nicht antwortet. Das Attribut `sensor.chip` enthaelt den gewaehlten Typ.

### Methoden

Funktionen, die ein Sensor nicht kennt, melden `NotImplementedError` mit einem
verstaendlichen Text (z. B. `einzelmessung()` beim SCD30).

#### Grundmessungen

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `messen(timeout_ms=None)` | tuple | `(co2_ppm, temperatur_c, feuchte_prozent)`, wartet auf neue Messung |
| `messen_co2()` | float | Aktuellster CO2-Wert in ppm (neu, falls vorhanden, sonst letzter Wert) |
| `messen_temperatur()` | float | Aktuellste Temperatur in °C |
| `messen_feuchte()` | float | Aktuellste relative Luftfeuchte in % |
| `daten_bereit()` | bool | True, wenn eine neue Messung abgeholt werden kann |
| `messreihe(n=10, pause_s=0, ausgabe=True)` | list | Liste von `(zeit_s, co2, temperatur, feuchte)`, Ausgabe als CSV |
| `einzelmessung(nur_temperatur_feuchte=False)` | tuple | **Nur SCD41:** eine Messung auf Abruf (5 s, bzw. 50 ms ohne CO2), stoppt die Dauermessung |

#### Messung steuern und Einstellungen

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `starten(luftdruck_mbar=0)` | - | Dauermessung starten, optional mit Luftdruck |
| `stoppen()` | - | Dauermessung stoppen |
| `set_luftdruck(mbar)` | - | Luftdruck-Kompensation (SCD30: 700-1400, 0 = aus; SCD4x: 700-1200), sendet nur bei Aenderung |
| `set_intervall(sekunden)` | - | SCD30: 2-1800 s (Flash); SCD4x: 5 oder 30 s |
| `lese_intervall()` | int | Eingestelltes Messintervall in s |
| `set_hoehe(meter)` | - | Hoehe ueber dem Meeresspiegel (SCD4x: max. 3000 m), ignoriert bei gesetztem Luftdruck |
| `lese_hoehe()` | int | Eingestellte Hoehe in m |
| `set_temperatur_offset(kelvin)` | - | Offset gegen Eigenerwaermung, nur ≥ 0 (SCD4x: max. 20 K) |
| `lese_temperatur_offset()` | float | Eingestellter Offset in K (Werkseinstellung SCD30: 0 K, SCD4x: 4 K) |
| `set_auto_kalibrierung(an)` | - | Automatische Selbstkalibrierung (ASC) ein/aus (Werkseinstellung SCD30: aus, SCD4x: an) |
| `lese_auto_kalibrierung()` | bool | True, wenn ASC aktiv |
| `lese_kalibrierwert()` | int | **Nur SCD30:** zuletzt gesetzter Referenzwert (nach Stromausfall 400) |
| `firmware_version()` | str | **Nur SCD30:** Firmware des Sensors, z. B. `'3.66'` |
| `seriennummer()` | str | **Nur SCD4x:** Seriennummer als Hex-Text |
| `selbsttest()` | bool | **Nur SCD4x:** eingebauter Selbsttest (10 s), True = in Ordnung |
| `reset()` | - | Neustart bzw. gespeicherte Einstellungen neu laden, Luftdruck-Kompensation aus |
| `zeige_einstellungen()` | - | Alle Einstellungen ausgeben |

#### Kalibrierung

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `kalibrieren(referenz_ppm=420, einlaufzeit_s=None)` | float | CO2 auf Referenzwert (400-2000 ppm) kalibrieren, Einlaufzeit SCD30 120 s, SCD4x 180 s. Rueckgabe: Korrektur in ppm |
| `kalibrieren_temperatur(referenz_c)` | float | Temperatur-Offset aus Referenzthermometer berechnen und setzen |

#### Didaktik: Datenuebertragung

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `lese_rohdaten(timeout_ms=None)` | bytes | Rohbytes der naechsten Messung (SCD30: 18, SCD4x: 9) |
| `erklaere_messung(rohdaten=None)` | tuple / None | Erklaert die Umrechnung Schritt fuer Schritt, Format an der Laenge erkannt, `None` bei CRC-Fehler |
| `crc8(daten)` | int | CRC-8 nach Sensirion (Polynom 0x31, Startwert 0xFF), bei allen Sensoren gleich |
| `erklaere_crc(daten=0xBEEF)` | int | CRC-Berechnung Bit fuer Bit ausgeben |
| `erklaere_float(bits)` | float | SCD30-Format: IEEE-754-Zahl zerlegen, z. B. `0x43C80000` -> 400.0 |
| `erklaere_umrechnung(roh_temperatur, roh_feuchte)` | tuple | SCD4x-Format: z. B. `0x6667, 0x5EB9` -> 25 °C, 37 % |

`crc8`, `erklaere_crc`, `erklaere_float` und `erklaere_umrechnung` funktionieren auch
ohne Sensor, z. B. `SCD.erklaere_float(0x43C80000)`.

#### Didaktik: Luftqualitaet

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `ampel(co2=None, gelb_ab=1000, rot_ab=2000)` | str | `'gruen'`, `'gelb'` oder `'rot'` |
| `lueftungsempfehlung(co2=None)` | str | Empfehlungstext passend zur Ampel |
| `anstieg_ppm_pro_minute(min_punkte=5)` | float / None | Steigung der Ausgleichsgeraden ueber die letzten 60 Messwerte |
| `minuten_bis(grenzwert=1000)` | float / None | Minuten bis zum Grenzwert (0 = erreicht, None = steigt nicht) |
| `verlauf_loeschen()` | - | Gespeicherte Werte fuer den Anstieg loeschen |

Konstanten: `SCD.GRENZE_GELB = 1000`, `SCD.GRENZE_ROT = 2000` (ppm, Umweltbundesamt).

#### Didaktik: Umrechnungen

Ohne Argumente verwenden alle Umrechnungen die aktuellen Messwerte.

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `co2_prozent(co2=None)` | float | Volumenprozent (1 % = 10 000 ppm) |
| `co2_mg_pro_m3(co2=None, temperatur=None, luftdruck_hpa=1013.25)` | float | Massenkonzentration in mg/m³ |
| `taupunkt(temperatur=None, feuchte=None)` | float | Taupunkt in °C (Magnus-Formel) |
| `absolute_feuchte(temperatur=None, feuchte=None)` | float | Wasserdampf in g/m³ |

## Beispiele

In allen Beispielen steht oben `CHIP = 'scd30'`. Fuer den SCD41 einfach auf `'scd41'` aendern.

- `beispiel_scd30.py`: Grundmessung von CO2, Temperatur und Feuchte
- `beispiel_scd30_ampel.py`: Lueftungsampel mit drei LEDs, Anstieg und Prognose
- `beispiel_scd30_erklaerung.py`: Rohbytes, CRC, IEEE 754 und SCD41-Ganzzahlen Schritt fuer Schritt, auch mit gestoerter Uebertragung
- `beispiel_scd30_kalibrierung.py`: Kalibrierung an Frischluft und Temperaturabgleich
- `beispiel_scd30_photosynthese.py`: Messreihe fuer ein Photosynthese-Experiment mit CSV-Datei
- `beispiel_scd41_einzelmessung.py`: SCD41 stromsparend mit Einzelmessungen und Selbsttest

### Zusatzbeispiele

1. Luftdruck-Kompensation mit BME280 am selben Bus:
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD
from nitbw_bme280 import BME280

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip='scd41')
bme = BME280(i2c)

while True:
    _, druck, _ = bme.read_all()
    sensor.set_luftdruck(druck)          # sendet nur, wenn sich der Wert aendert
    print("CO2: {:.0f} ppm bei {:.0f} hPa".format(sensor.messen()[0], druck))
```

2. Atemluft-Experiment: Wie schnell steigt CO2?
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip='scd30')

print("Jetzt 30 s lang vorsichtig in Richtung Sensor ausatmen ...")
sensor.verlauf_loeschen()
for _ in range(15):                       # 15 Messungen = 30 s (SCD41: 6 Messungen)
    print("{:.0f} ppm".format(sensor.messen()[0]))
print("Anstieg: {:+.0f} ppm/min".format(sensor.anstieg_ppm_pro_minute()))
```

3. Zwei Messprinzipien im Vergleich: SCD30 (NDIR) und SCD41 (photoakustisch) am selben Bus:
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
ndir = SCD(i2c, chip='scd30', intervall_s=5)     # gleiches Intervall wie der SCD41
pas = SCD(i2c, chip='scd41')

while True:
    a = pas.messen()[0]
    b = ndir.messen_co2()
    print("SCD30: {:5.0f} ppm   SCD41: {:5.0f} ppm   Differenz: {:+4.0f} ppm".format(b, a, a - b))
```

4. Umrechnungen: Was bedeuten die Zahlen?
```python
co2, temperatur, feuchte = sensor.messen()
print("{:.0f} ppm = {:.3f} %".format(co2, sensor.co2_prozent(co2)))
print("         = {:.0f} mg CO2 pro m3 Luft".format(sensor.co2_mg_pro_m3()))
print("Taupunkt:         {:.1f} C".format(sensor.taupunkt()))
print("Absolute Feuchte: {:.1f} g/m3".format(sensor.absolute_feuchte()))
```

5. CO2-Ampel auf dem OLED-Display:
```python
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD
from nitbw_oled import OLED

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip='scd41')
oled = OLED(i2c, chip='ssd1306')

while True:
    co2, temperatur, feuchte = sensor.messen()
    oled.clear()
    oled.print("CO2 {:.0f} ppm".format(co2), 0, 0)
    oled.print("{:.1f} C  {:.0f} %".format(temperatur, feuchte), 0, 16)
    oled.print(sensor.lueftungsempfehlung(co2), 0, 32)
    oled.show()
```

6. Datenformate selbst nachrechnen (ohne Sensor):
```python
from nitbw_scd30 import SCD

print(hex(SCD.crc8(bytes([0xBE, 0xEF]))))   # 0x92 laut Datenblatt
SCD.erklaere_float(0x43C80000)              # SCD30: 400 ppm laut Datenblatt
SCD.erklaere_umrechnung(0x6667, 0x5EB9)     # SCD41: 25 C und 37 % laut Datenblatt
```

7. Langsame Messreihe ueber eine Schulstunde:
```python
sensor.set_intervall(30)                  # SCD30: nur einmal setzen (Flash-Speicher!)
werte = sensor.messreihe(n=90)            # 90 x 30 s = 45 min, CSV-Ausgabe
```

### Fehlersuche

- **`RuntimeError: SCD30/SCD41 nicht gefunden`**: Verkabelung pruefen (SDA/SCL vertauscht?).
  Mit `i2c.scan()` pruefen, welche Adresse auftaucht: 97 (0x61) = SCD30, 98 (0x62) = SCD4x.
  Passt `chip=` zum Sensor? Beim SCD30 darf SEL nicht an VDD liegen.
- **`OSError: [Errno 116] ETIMEDOUT`** (SCD30): Der Sensor haelt den Takt laenger fest als
  erlaubt (Clock-Stretching). `SoftI2C(..., freq=50000, timeout=200000)` verwenden. Der
  Hardware-I2C (`I2C(0, ...)`) kommt damit nicht immer zurecht.
- **`OSError: ... Pruefsummenfehler (CRC)`**: Die Uebertragung ist gestoert. Kabel kurz
  halten (unter 30 cm), Takt senken, Pull-ups pruefen.
- **`OSError: keine neue Messung`**: Die Dauermessung ist gestoppt (z. B. nach
  `einzelmessung()` oder `autostart=False`). `sensor.starten()` aufrufen.
- **`NotImplementedError`**: Die Funktion gibt es beim gewaehlten Sensor nicht, z. B.
  `firmware_version()` beim SCD41 oder `einzelmessung()` beim SCD30/SCD40.
- **SCD41: kurze Pause nach Einstellungen**: Der SCD4x nimmt Einstellungen nur im Leerlauf
  an. Die Bibliothek stoppt die Messung dafuer, die naechste Messung kommt dann nach ca. 5 s.
- **CO2-Werte zu hoch oder zu niedrig**: `kalibrieren()` an Frischluft ausfuehren.
  Die ersten Minuten nach dem Einschalten sind die Werte noch ungenau.
- **Temperatur zu hoch**: Der Sensor erwaermt sich selbst. Nach 10 Minuten Laufzeit
  `kalibrieren_temperatur(referenz_c)` mit einem genauen Thermometer ausfuehren.
- **Werte steigen beim Anhauchen sehr stark an**: normal. Ausgeatmete Luft enthaelt
  ca. 4 % CO2 (= 40 000 ppm). Das liegt weit ueber dem spezifizierten Messbereich.
- **Automatische Selbstkalibrierung (ASC)**: nur einschalten bzw. eingeschaltet lassen, wenn
  der Sensor regelmaessig Frischluft sieht. Beim SCD41 ist sie ab Werk **an**.
- **Speicher schonen**: `set_intervall` (SCD30), `set_hoehe`, `set_temperatur_offset` und
  `set_auto_kalibrierung` nicht in einer Schleife aufrufen.

## Lizenz

MIT-Lizenz, siehe zentrale Datei `LICENSE` im Repository-Root.
