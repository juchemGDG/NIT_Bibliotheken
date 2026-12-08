"""
Beispiel fuer NIT Bibliothek: SCD30 / SCD4x
Zeigt: CO2-Kalibrierung an Frischluft und Temperaturabgleich
Hardware: Sensirion SCD30 (Adresse 0x61) oder SCD41 (Adresse 0x62) am I2C-Bus,
          optional ein genaues Referenzthermometer
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD


# --- Initialisierung ---
CHIP = 'scd30'      # oder 'scd41' / 'scd40'

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
# Sensirion empfiehlt fuer die Kalibrierung das kuerzeste Intervall
# (SCD30: 2 s, SCD4x: 5 s - kleinere Werte ergeben beim SCD4x automatisch 5 s)
sensor = SCD(i2c, chip=CHIP, intervall_s=2)

# CO2-Gehalt der Aussenluft (heute ca. 420-430 ppm)
AUSSENLUFT_PPM = 420

# Temperatur eines genauen Referenzthermometers in Grad C.
# None = Temperaturabgleich ueberspringen
REFERENZ_TEMPERATUR = None

# --- Hauptprogramm ---
print("=== {} Kalibrierung ===".format(CHIP.upper()))
print()
print("Einstellungen vorher:")
sensor.zeige_einstellungen()
print()

# Schritt 1: CO2 an Frischluft kalibrieren
print("Schritt 1: Sensor ins Freie oder an ein weit offenes Fenster stellen.")
print("Nicht anhauchen und nicht direkt daneben stehen!")
input("Enter druecken, wenn der Sensor an der Frischluft steht ... ")
sensor.kalibrieren(AUSSENLUFT_PPM)
print()

# Schritt 2: Temperatur abgleichen (optional)
if REFERENZ_TEMPERATUR is not None:
    print("Schritt 2: Temperatur mit Referenzthermometer abgleichen")
    sensor.kalibrieren_temperatur(REFERENZ_TEMPERATUR)
    print()

# Selbstkalibrierung aus: Im Klassenzimmer gibt es nicht immer genug
# Frischluft, dann wuerde die ASC falsch nachregeln.
# (Werkseinstellung: SCD30 aus, SCD41 an)
sensor.set_auto_kalibrierung(False)

print("Einstellungen nachher:")
sensor.zeige_einstellungen()
print()
print("Kontrollmessung (sollte jetzt etwa {} ppm zeigen):".format(AUSSENLUFT_PPM))
for _ in range(5):
    co2, temperatur, feuchte = sensor.messen()
    print("  CO2: {:.0f} ppm   Temperatur: {:.1f} C".format(co2, temperatur))
