"""
Beispiel fuer NIT Bibliothek: MPU6050
Zeigt: I2C-Scan, automatische Chiperkennung (MPU6050 oder MPU6500) und Diagnose
Hardware: MPU6050 (GY-521) oder MPU6500 (GY-6500) am I2C-Bus (Adresse 0x68 oder 0x69)

Viele guenstige "MPU6050"-Module tragen einen MPU6500. Die Bibliothek erkennt
den Chip am WHO_AM_I-Register:
    0x68 -> MPU6050
    0x70 -> MPU6500
Fuer beide Chips gilt dieselbe API.
"""

from machine import I2C, Pin
from nitbw_mpu6050 import MPU6050
from time import sleep_ms


# --- Initialisierung ---

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)

# --- I2C-Bus scannen ---

geraete = i2c.scan()
print("Gefundene I2C-Adressen:", [hex(a) for a in geraete])

if MPU6050.ADDRESS in geraete:
    adresse = MPU6050.ADDRESS
elif MPU6050.ADDRESS_ALT in geraete:
    adresse = MPU6050.ADDRESS_ALT
else:
    raise SystemExit("Kein Sensor an 0x68 oder 0x69 gefunden - Verkabelung pruefen!")

# --- Sensor initialisieren und Chip erkennen ---

try:
    sensor = MPU6050(i2c, addr=adresse)
except RuntimeError as fehler:
    # z. B. 0x71 = MPU9250, 0x98 = ICM-20689: anderer Chip auf dem Modul
    raise SystemExit(f"Fehler: {fehler}")

print()
print(f"Adresse:   0x{sensor.addr:02X}")
print(f"Chip:      {sensor.chip_name}")
print(f"WHO_AM_I:  0x{sensor.chip_id:02X}")
print(f"Erreichbar: {sensor.is_available()}")

if sensor.chip_name == "MPU6500":
    print("Hinweis: set_dlpf() wirkt beim MPU6500 nur auf das Gyroskop.")

print()

# --- Kurzer Funktionstest ---

print("--- Funktionstest (Strg+C zum Beenden) ---")
while True:
    # __str__ liefert Chipname, Adresse und alle Messwerte
    print(sensor)
    sleep_ms(500)
