"""
Beispiel fuer NIT Bibliothek: SCD30 / SCD4x
Zeigt: Messreihe fuer ein Experiment - Photosynthese einer Pflanze
       in einem geschlossenen Glas (CO2 sinkt im Licht, steigt im Dunkeln)
Hardware: Sensirion SCD30 (Adresse 0x61) oder SCD41 (Adresse 0x62) am I2C-Bus,
          grosses Glas mit Deckel, kleine Topfpflanze mit vielen Blaettern, Lampe
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD


# --- Initialisierung ---
CHIP = 'scd30'      # oder 'scd41' / 'scd40'

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip=CHIP)

ANZAHL = 40          # Anzahl Messpunkte
PAUSE_S = 30         # Abstand zwischen den Messpunkten in Sekunden
DATEI = "messreihe.csv"

# --- Hauptprogramm ---
print("=== Photosynthese-Experiment ===")
print("Pflanze und Sensor ins Glas stellen, Deckel schliessen, Lampe an.")
print("Dauer: ca. {} Minuten".format(ANZAHL * PAUSE_S // 60))
print()

werte = sensor.messreihe(n=ANZAHL, pause_s=PAUSE_S)

# Messreihe als CSV speichern (in Thonny herunterladen und in einer
# Tabellenkalkulation als Diagramm darstellen)
with open(DATEI, "w") as datei:
    datei.write("zeit_s;co2_ppm;temperatur_c;feuchte_prozent\n")
    for zeit_s, co2, temperatur, feuchte in werte:
        datei.write("{:.1f};{:.1f};{:.2f};{:.1f}\n".format(zeit_s, co2, temperatur, feuchte))

# Auswertung
co2_start = werte[0][1]
co2_ende = werte[-1][1]
dauer_min = (werte[-1][0] - werte[0][0]) / 60
print()
print("=== Auswertung ===")
print("CO2 am Anfang: {:.0f} ppm".format(co2_start))
print("CO2 am Ende:   {:.0f} ppm".format(co2_ende))
print("Aenderung:     {:+.0f} ppm in {:.1f} min".format(co2_ende - co2_start, dauer_min))
steigung = sensor.anstieg_ppm_pro_minute()
if steigung is not None:
    print("Steigung der Ausgleichsgeraden: {:+.1f} ppm/min".format(steigung))
print()
if co2_ende < co2_start:
    print("CO2 ist gesunken: Die Pflanze nimmt CO2 auf (Photosynthese).")
else:
    print("CO2 ist gestiegen: Die Atmung ueberwiegt (zu wenig Licht?).")
print("Messwerte gespeichert in '{}'".format(DATEI))
