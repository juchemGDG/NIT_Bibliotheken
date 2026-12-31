"""
Beispiel fuer NIT Bibliothek: OLED
Zeigt: Boxplot einer Messreihe - platzsparend und mit Kennwerten
Hardware: 128x64 OLED (SSD1306 oder SH1106) per I2C
"""

from machine import I2C, Pin
from nitbw_oled import OLED
import random
import time


# --- Initialisierung ---
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
oled = OLED(i2c, chip='ssd1306', logo=False)

# Zwei Messreihen in Grad C (z. B. Temperatur in zwei Raeumen)
raum_a = [21.2, 21.8, 22.0, 22.3, 22.5, 22.9, 23.4, 24.1]
raum_b = [19.8, 20.5, 20.9, 21.0, 21.4, 21.6, 22.8, 25.0]


def messe_temperatur():
    """Simuliert einen Temperatursensor (hier z. B. den BME280 abfragen)."""
    return (220 + random.randint(-15, 15)) / 10


# --- Hauptprogramm ---
# 1) Platzsparend: zwei Boxplots auf derselben Skala vergleichen
oled.clear()
oled.print("Raum A", 0, 0, font='sans')
oled.boxplot(0, 9, 128, 16, raum_a, 19, 26)
oled.print("Raum B", 0, 28, font='sans')
oled.boxplot(0, 37, 128, 16, raum_b, 19, 26)
oled.print("19", 0, 56, font='sans')
oled.print("26°C", 105, 56, font='sans')
oled.show()
time.sleep(5)

# 2) Mit Kennwerten: Skala, Median, Quartile, Minimum, Maximum, Anzahl
oled.clear()
kennwerte = oled.boxplot(0, 0, 128, 64, raum_b, 19, 26, details=True)
oled.show()
print("Kennwerte Raum B:", kennwerte)
time.sleep(5)

# 3) Live: Boxplot der letzten 30 Messwerte
messwerte = []
while True:
    messwerte.append(messe_temperatur())
    if len(messwerte) > 30:
        messwerte.pop(0)

    oled.clear()
    oled.print("Temperatur live", 0, 0, font='sans')
    oled.boxplot(0, 10, 128, 54, messwerte, 20, 24, details=True)
    oled.show()
    time.sleep(1)
