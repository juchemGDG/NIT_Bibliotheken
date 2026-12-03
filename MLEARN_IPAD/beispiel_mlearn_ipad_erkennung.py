"""
Beispiel fuer NIT Bibliothek: MLEARN_IPAD
Zeigt: Farben live erkennen mit gespeichertem Modell
Hardware: ESP32 + AS7262 (I2C), Datei modell.json auf dem Board
"""

from machine import I2C, Pin
from nitbw_as7262 import AS7262
from nitbw_mlearn_ipad import MLearn
import time

# --- Initialisierung ---
LABELS = {1: "Weiss", 2: "Gelb", 5: "Rot", 7: "Gruen", 10: "Blau"}

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = AS7262(i2c, led='messen')

model = MLearn()
typ = model.load_model('modell.json')
# Passende Vorhersage waehlen, z. B. predict_tree
vorhersage = getattr(model, 'predict_' + typ)

# --- Hauptprogramm ---
while True:
    label = vorhersage(sensor.messen_roh_liste())
    print(LABELS.get(int(label), "Unbekannt"))
    time.sleep(1)
