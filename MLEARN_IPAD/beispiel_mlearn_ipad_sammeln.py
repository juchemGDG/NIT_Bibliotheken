"""
Beispiel fuer NIT Bibliothek: MLEARN_IPAD
Zeigt: Eigene Farbdaten per Taster sammeln und als CSV speichern
Hardware: ESP32 + AS7262 (I2C) + Taster zwischen GPIO 12 und GND
"""

from machine import I2C, Pin
from nitbw_as7262 import AS7262
from nitbw_datensammler import DatenSammler

# --- Initialisierung ---
LABELS = {1: "Weiss", 2: "Gelb", 5: "Rot", 7: "Gruen", 10: "Blau"}

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = AS7262(i2c, led='messen')
sammler = DatenSammler(
    taster_pin=12,
    csv_datei='meine_farben.csv',
    spaltennamen=['violett', 'blau', 'gruen', 'gelb', 'orange', 'rot', 'label']
)

# --- Hauptprogramm ---
# MLearn wird hier absichtlich nicht importiert: Das spart RAM.
sammler.sammle(sensor.messen_roh_liste, LABELS, messungen_pro_label=10)
