"""
Beispiel fuer NIT Bibliothek: SCD30 / SCD4x
Zeigt: CO2-Lueftungsampel fuer das Klassenzimmer mit Trend und Prognose
Hardware: Sensirion SCD30 oder SCD41 am I2C-Bus, je eine LED (gruen, gelb, rot)
          mit Vorwiderstand (220 Ohm) an GPIO 25, 26 und 27
"""

from machine import SoftI2C, Pin
from nitbw_scd30 import SCD


# --- Initialisierung ---
CHIP = 'scd30'      # oder 'scd41' / 'scd40'

i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip=CHIP)

led_gruen = Pin(25, Pin.OUT)
led_gelb = Pin(26, Pin.OUT)
led_rot = Pin(27, Pin.OUT)


def zeige_ampel(farbe):
    """Schaltet genau die LED ein, die zur Ampelfarbe passt."""
    led_gruen.value(farbe == 'gruen')
    led_gelb.value(farbe == 'gelb')
    led_rot.value(farbe == 'rot')


# --- Hauptprogramm ---
print("=== CO2-Ampel ===")
print("gruen: unter 1000 ppm | gelb: 1000-2000 ppm | rot: ab 2000 ppm")
print("(Leitwerte des Umweltbundesamts)")
print()

while True:
    co2 = sensor.messen()[0]
    farbe = sensor.ampel(co2)
    zeige_ampel(farbe)

    print("CO2: {:5.0f} ppm  [{:<5}]  {}".format(co2, farbe, sensor.lueftungsempfehlung(co2)))

    # Trend aus den letzten Messungen (lineare Regression)
    anstieg = sensor.anstieg_ppm_pro_minute()
    if anstieg is not None:
        zeile = "      Anstieg: {:+.1f} ppm/min".format(anstieg)
        minuten = sensor.minuten_bis(1000)
        if minuten is not None and minuten > 0:
            zeile += "  ->  1000 ppm in ca. {:.0f} min".format(minuten)
        print(zeile)
