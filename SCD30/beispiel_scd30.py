"""
Beispiel fuer NIT Bibliothek: SCD30 / SCD4x
Zeigt: Grundlegende Messung von CO2, Temperatur und Luftfeuchte
Hardware: Sensirion SCD30 (Adresse 0x61) oder SCD41 (Adresse 0x62) am I2C-Bus
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD


# --- Initialisierung ---
# Sensortyp: 'scd30', 'scd40' oder 'scd41'
CHIP = 'scd30'

# Der SCD30 braucht einen langsamen Takt (max. 100 kHz, empfohlen 50 kHz)
# und haelt beim Antworten den Takt bis zu 150 ms fest (Clock-Stretching).
# SoftI2C mit grossem timeout (in Mikrosekunden) kommt damit sicher zurecht.
# Der SCD41 kommt mit diesen Einstellungen ebenfalls zurecht.
# ESP32 Standard: SCL=22, SDA=21
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)

# Sensor initialisieren, die Dauermessung startet automatisch
sensor = SCD(i2c, chip=CHIP)

# --- Hauptprogramm ---
print("=== {} Grundbeispiel ===".format(CHIP.upper()))
if CHIP == 'scd30':
    print("Firmware: {}".format(sensor.firmware_version()))
else:
    print("Seriennummer: {}".format(sensor.seriennummer()))
print("Der Sensor misst selbststaendig alle {} Sekunden.".format(sensor.lese_intervall()))
print()

while True:
    # messen() wartet, bis eine neue Messung vorliegt (kein sleep noetig)
    co2, temperatur, feuchte = sensor.messen()
    print("CO2: {:5.0f} ppm  |  Temperatur: {:5.1f} C  |  Feuchte: {:4.1f} %".format(
        co2, temperatur, feuchte))
