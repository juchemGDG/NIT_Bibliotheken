"""
Beispiel fuer NIT Bibliothek: SCD30 / SCD4x
Zeigt: Was auf dem I2C-Bus passiert - Rohbytes, CRC-Pruefsumme und
       Zahlenformate Schritt fuer Schritt (SCD30: Gleitkommazahlen nach
       IEEE 754, SCD41: 16-Bit-Ganzzahlen mit Umrechnungsformel)
Hardware: Sensirion SCD30 (Adresse 0x61) oder SCD41 (Adresse 0x62) am I2C-Bus
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD


# --- Initialisierung ---
CHIP = 'scd30'      # oder 'scd41' / 'scd40'

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip=CHIP)

# Beispiel aus dem SCD30-Datenblatt: 439 ppm, 27.2 Grad C, 48.8 %
# (je 2 Datenbytes + 1 CRC, zwei Gruppen pro Messwert = 18 Bytes)
DATENBLATT_SCD30 = bytes([0x43, 0xDB, 0xCB, 0x8C, 0x2E, 0x8F,
                          0x41, 0xD9, 0x70, 0xE7, 0xFF, 0xF5,
                          0x42, 0x43, 0xBF, 0x3A, 0x1B, 0x74])

# Beispiel aus dem SCD4x-Datenblatt: 500 ppm, 25 Grad C, 37 %
# (je 2 Datenbytes + 1 CRC, eine Gruppe pro Messwert = 9 Bytes)
DATENBLATT_SCD4X = bytes([0x01, 0xF4, 0x33,
                          0x66, 0x67, 0xA2,
                          0x5E, 0xB9, 0x3C])

# --- Hauptprogramm ---
print("##### Teil 1: Wie funktioniert die Pruefsumme? #####")
print("Beispiel aus dem Datenblatt: Daten 0xBEEF ergeben CRC 0x92")
print("(SCD30 und SCD41 verwenden dieselbe Pruefsumme)")
print()
sensor.erklaere_crc(0xBEEF)

print()
print("##### Teil 2: SCD30 - wie wird aus 32 Bit eine Kommazahl? #####")
print("Beispiel aus dem Datenblatt: 0x43C80000 entspricht 400 ppm")
print()
sensor.erklaere_float(0x43C80000)

print()
print("##### Teil 3: SCD30-Messung aus dem Datenblatt entschluesseln #####")
print()
sensor.erklaere_messung(DATENBLATT_SCD30)

print()
print("##### Teil 4: SCD41-Messung aus dem Datenblatt entschluesseln #####")
print("Der SCD41 sendet Ganzzahlen statt Kommazahlen - nur 9 statt 18 Bytes.")
print()
sensor.erklaere_messung(DATENBLATT_SCD4X)

print()
print("##### Teil 5: Echte Messung vom Sensor ({}) #####".format(CHIP.upper()))
print("Warte auf die naechste Messung ...")
print()
sensor.erklaere_messung()

print()
print("##### Teil 6: Was passiert bei einem Uebertragungsfehler? #####")
print("Wir verfaelschen ein einzelnes Bit im ersten CO2-Byte:")
print()
gestoert = bytearray(DATENBLATT_SCD30)
gestoert[0] = gestoert[0] ^ 0x01
sensor.erklaere_messung(bytes(gestoert))
