"""
Beispiel fuer NIT Bibliothek: MLEARN_IPAD
Zeigt: Eigene Farbdaten per Taster sammeln und als CSV speichern
Hardware: ESP32 + AS7262 (I2C) + Taster zwischen GPIO 12 und GND
"""

from machine import I2C, Pin
from nitbw_as7262 import AS7262
import time

# --- Initialisierung ---
DATEI = 'meine_farben.csv'
LABELS = {1: "Weiss", 2: "Gelb", 5: "Rot", 7: "Gruen", 10: "Blau"}
MESSUNGEN = 10

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = AS7262(i2c, led='messen')
taster = Pin(12, Pin.IN, Pin.PULL_UP)

# --- Hauptprogramm ---
# MLearn wird hier absichtlich nicht importiert: Das spart RAM.
with open(DATEI, 'w') as f:
    f.write('violett,blau,gruen,gelb,orange,rot,label\n')
    for label in sorted(LABELS):
        print("{}: {} x Taster druecken".format(LABELS[label], MESSUNGEN))
        for i in range(MESSUNGEN):
            while taster.value():
                time.sleep_ms(20)
            werte = sensor.messen_roh_liste()
            f.write(','.join(str(w) for w in werte + [label]) + '\n')
            print(i + 1, werte)
            while not taster.value():
                time.sleep_ms(20)
            time.sleep_ms(50)  # Entprellen
print("Fertig:", DATEI)
