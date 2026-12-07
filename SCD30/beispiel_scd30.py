"""
Beispiel fuer NIT Bibliothek: SCD30
Zeigt: Grundlegende Messung von CO2, Temperatur und Luftfeuchte
Hardware: Sensirion SCD30 am I2C-Bus (Adresse 0x61)
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD30


# --- Initialisierung ---
# Der SCD30 braucht einen langsamen Takt (max. 100 kHz, empfohlen 50 kHz)
# und haelt beim Antworten den Takt bis zu 150 ms fest (Clock-Stretching).
# SoftI2C mit grossem timeout (in Mikrosekunden) kommt damit sicher zurecht.
# ESP32 Standard: SCL=22, SDA=21
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)

# Sensor initialisieren: Messintervall 2 s, Dauermessung startet automatisch
sensor = SCD30(i2c)

# --- Hauptprogramm ---
print("=== SCD30 Grundbeispiel ===")
print("Firmware: {}".format(sensor.firmware_version()))
print("Der Sensor misst selbststaendig alle 2 Sekunden.")
print()

while True:
    # messen() wartet, bis eine neue Messung vorliegt (kein sleep noetig)
    co2, temperatur, feuchte = sensor.messen()
    print("CO2: {:5.0f} ppm  |  Temperatur: {:5.1f} C  |  Feuchte: {:4.1f} %".format(
        co2, temperatur, feuchte))
