"""
Beispiel fuer NIT Bibliothek: SCD30
Zeigt: Was auf dem I2C-Bus passiert - Rohbytes, CRC-Pruefsumme und
       IEEE-754-Gleitkommazahlen Schritt fuer Schritt
Hardware: Sensirion SCD30 am I2C-Bus (Adresse 0x61)
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD30


# --- Initialisierung ---
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD30(i2c)

# Beispiel aus dem Sensirion-Datenblatt: 439 ppm, 27.2 Grad C, 48.8 %
DATENBLATT = bytes([0x43, 0xDB, 0xCB, 0x8C, 0x2E, 0x8F,
                    0x41, 0xD9, 0x70, 0xE7, 0xFF, 0xF5,
                    0x42, 0x43, 0xBF, 0x3A, 0x1B, 0x74])

# --- Hauptprogramm ---
print("##### Teil 1: Wie funktioniert die Pruefsumme? #####")
print("Beispiel aus dem Datenblatt: Daten 0xBEEF ergeben CRC 0x92")
print()
sensor.erklaere_crc(0xBEEF)

print()
print("##### Teil 2: Wie wird aus 32 Bit eine Kommazahl? #####")
print("Beispiel aus dem Datenblatt: 0x43C80000 entspricht 400 ppm")
print()
sensor.erklaere_float(0x43C80000)

print()
print("##### Teil 3: Messung aus dem Datenblatt entschluesseln #####")
print()
sensor.erklaere_messung(DATENBLATT)

print()
print("##### Teil 4: Echte Messung vom Sensor #####")
print("Warte auf die naechste Messung ...")
print()
sensor.erklaere_messung()

print()
print("##### Teil 5: Was passiert bei einem Uebertragungsfehler? #####")
print("Wir verfaelschen ein einzelnes Bit im ersten CO2-Byte:")
print()
gestoert = bytearray(DATENBLATT)
gestoert[0] = gestoert[0] ^ 0x01
sensor.erklaere_messung(bytes(gestoert))
