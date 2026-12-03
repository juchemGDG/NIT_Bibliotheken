"""
Beispiel fuer NIT Bibliothek: MLEARN_IPAD
Zeigt: Gesten einlernen und live erkennen (kNN)
Hardware: ESP32 + GY-61 (XOUT -> GPIO34, YOUT -> GPIO35, ZOUT -> GPIO32)
"""

from nitbw_mlearn_ipad import MLearn
from nitbw_gy61 import GY61
import math
import time

# --- Initialisierung ---
NEU_LERNEN = True   # Nach dem Einlernen auf False setzen
DATEI = 'gesten.json'
WIEDERHOLUNGEN = 8  # Messfenster je Geste (je ca. 1 Sekunde)
GESTEN = ["Ruhe", "Links-Rechts", "Vor-Zurueck", "Auf-Ab"]

sensor = GY61(x_pin=34, y_pin=35, z_pin=32)
model = MLearn(k=3)


def miss_geste(n=50):
    """Misst ca. 1 Sekunde und gibt die Streuung je Achse zurueck."""
    summe = [0.0] * 3
    quadrate = [0.0] * 3
    for _ in range(n):
        for i, a in enumerate(sensor.lesen_g()):
            summe[i] += a
            quadrate[i] += a * a
        time.sleep_ms(20)
    # Viel Bewegung auf einer Achse = grosse Streuung
    return [math.sqrt(max(0.0, q / n - (s / n) ** 2))
            for s, q in zip(summe, quadrate)]


# --- Hauptprogramm ---
if NEU_LERNEN:
    for label, name in enumerate(GESTEN):
        print("Gleich dauerhaft ausfuehren:", name)
        time.sleep(3)
        print("Los!")
        for _ in range(WIEDERHOLUNGEN):
            model.add_sample(miss_geste(), label)
        print("Stopp.")
    model.train_knn()
    model.save_model(DATEI, 'knn')
else:
    model.load_model(DATEI)

print("Erkennung laeuft ...")
while True:
    print(GESTEN[int(model.predict_knn(miss_geste()))])
