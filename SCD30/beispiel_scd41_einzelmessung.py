"""
Beispiel fuer NIT Bibliothek: SCD30 / SCD4x
Zeigt: Stromsparende Einzelmessungen mit dem SCD41 (z. B. fuer Batteriebetrieb)
       und die schnelle Messung nur von Temperatur und Feuchte
Hardware: Sensirion SCD41 am I2C-Bus (Adresse 0x62)
          (der SCD40 kann keine Einzelmessung, dort beispiel_scd30.py verwenden)
"""

from machine import SoftI2C, Pin
from time import sleep
from nitbw_scd30 import SCD


# --- Initialisierung ---
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)

# autostart=False: keine Dauermessung, der Sensor bleibt im Leerlauf
sensor = SCD(i2c, chip='scd41', autostart=False)

PAUSE_S = 60         # Abstand zwischen den CO2-Messungen in Sekunden

# --- Hauptprogramm ---
print("=== SCD41 Einzelmessung ===")
print("Seriennummer: {}".format(sensor.seriennummer()))
print("Selbsttest (10 s) ...")
print("Sensor in Ordnung" if sensor.selbsttest() else "Selbsttest FEHLGESCHLAGEN")
print()

# Die erste Einzelmessung nach dem Einschalten ist laut Datenblatt ungenau
print("Erste Messung (wird verworfen) ...")
sensor.einzelmessung()

while True:
    # Temperatur und Feuchte gehen in 50 ms, CO2 ist dann None
    _, temperatur, feuchte = sensor.einzelmessung(nur_temperatur_feuchte=True)
    print("Schnell:  Temperatur {:.1f} C  Feuchte {:.1f} %".format(temperatur, feuchte))

    # Vollstaendige Messung mit CO2 dauert 5 s
    co2, temperatur, feuchte = sensor.einzelmessung()
    print("Komplett: CO2 {:.0f} ppm  Temperatur {:.1f} C  Feuchte {:.1f} %  -> {}".format(
        co2, temperatur, feuchte, sensor.ampel(co2)))

    # Bis zur naechsten Messung ist der Sensor im Leerlauf und spart Strom
    sleep(PAUSE_S)
