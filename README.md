# NIT Bibliotheken - ESP32 MicroPython

Konsolidierte Bibliothekssammlung fuer den NIT-Unterricht mit einheitlichem Namensschema:
- Bibliotheken: `nitbw_<name>.py`
- Beispiele: `beispiel_<thema>.py`

Konventionen fuer neue Bibliotheken sind in [`.github/copilot-instructions.md`](.github/copilot-instructions.md) dokumentiert.

## Verfuegbare Bibliotheken

| Bibliothek | Moduldatei | Beispiele (Auswahl) | Version |
|---|---|---|---|
| LCD | `LCD/nitbw_lcd.py` | `LCD/beispiel_lcd.py`, `LCD/beispiel_lcd_funktionen.py` | 1.2.0 |
| OLED | `OLED/nitbw_oled.py` | `OLED/beispiel_oled_schnellstart.py`, `OLED/beispiel_oled.py` | 1.5.0 |
| BME280 | `BME280/nitbw_bme280.py` | `BME280/beispiel_bme280.py` | 1.1.1 |
| DS18B20 | `DS18B20/nitbw_ds18b20.py` | `DS18B20/beispiel_ds18b20.py`, `DS18B20/beispiel_ds18b20_mehrere.py` | 1.0.0 |
| COMPASS | `COMPASS/nitbw_compass.py` | `COMPASS/beispiel_compass.py`, `COMPASS/beispiel_compass_rotation.py` | 1.3.0 |
| MLEARN | `MLEARN/nitbw_mlearn.py` | `MLEARN/beispiel_mlearn.py` | 2.3.0 |
| MLEARN_IPAD | `MLEARN_IPAD/nitbw_mlearn_ipad.py` | `MLEARN_IPAD/beispiel_mlearn_ipad.py`, `MLEARN_IPAD/beispiel_mlearn_ipad_sammeln.py`, `MLEARN_IPAD/beispiel_mlearn_ipad_erkennung.py`, `MLEARN_IPAD/beispiel_mlearn_ipad_gesten.py` | 1.0.0 |
| MLEARN-Vibration | `MLEARN/nitbw_vibration.py` | `MLEARN/beispiel_vibration_adxl345.py` | 1.0.0 |
| MLEARN_IPAD-Datensammler | `MLEARN_IPAD/nitbw_datensammler.py` | `MLEARN_IPAD/beispiel_mlearn_ipad_sammeln.py` | 1.0.0 |
| MLEARN-Datensammler | `MLEARN/nitbw_datensammler.py` | `MLEARN/beispiel_mlearn_phase1_as7262.py`, `MLEARN/beispiel_mlearn_phase1_tcs3200.py` | 1.0.0 |
| AS7262 | `AS7262/nitbw_as7262.py` | `AS7262/beispiel_as7262.py`, `AS7262/beispiel_as7262_kalibriert.py` | 2.0.0 |
| RTC | `RTC/nitbw_rtc.py` | `RTC/beispiel_rtc.py`, `RTC/beispiel_rtc_komplett.py` | 1.2.0 |
| Servo | `Servo/nitbw_servo.py` | `Servo/beispiel_servo.py`, `Servo/beispiel_servo_continuous.py` | 1.1.1 |
| Ultraschall | `ULTRASCHALL/nitbw_ultraschall.py` | `ULTRASCHALL/beispiel_ultraschall.py`, `ULTRASCHALL/beispiel_ultraschall_einparkhilfe.py` | 1.0.0 |
| TOF | `TOF/nitbw_tof.py` | `TOF/beispiel_tof.py`, `TOF/beispiel_tof_modi.py`, `TOF/beispiel_tof_kalibrierung.py` | 1.2.0 |
| TCS3200 | `TCS3200/nitbw_tcs3200.py` | `TCS3200/beispiel_tcs3200.py`, `TCS3200/beispiel_tcs3200_rgb.py` | 1.0.0 |
| ESPNOW | `ESPNOW/nitbw_espnow.py` | `ESPNOW/beispiel_espnow.py`, `ESPNOW/beispiel_espnow_json.py` | 1.1.0 |
| ESPNOW-MQTT | `ESPNOW/nitbw_espnow_mqtt.py` | `ESPNOW/beispiel_espnow_mqtt_broker.py`, `ESPNOW/beispiel_espnow_mqtt_client_publish.py`, `ESPNOW/beispiel_espnow_mqtt_client_subscribe.py` | 2.1.0 |
| MQTT | `MQTT/nitbw_mqtt.py` | `MQTT/beispiel_mqtt.py`, `MQTT/beispiel_mqtt_reconnect.py` | 1.0.0 |
| MP3 | `MP3/nitbw_mp3.py` | `MP3/beispiel_mp3.py`, `MP3/beispiel_mp3_ordner.py` | 1.0.0 |
| INA219 | `INA219/nitbw_ina219.py` | `INA219/beispiel_ina219.py`, `INA219/beispiel_ina219_lastprofil.py` | 1.0.0 |
| ADS1015 | `ADS1015/nitbw_ads1015.py` | `ADS1015/beispiel_ads1015.py`, `ADS1015/beispiel_ads1015_differenzial.py` | 1.0.0 |
| NITON | `NITON/nitbw_niton.py` | `NITON/beispiel_niton.py`, `NITON/beispiel_niton_listen.py` | 2.1.1 |
| TOENE | `TOENE/nitbw_toene.py` | `TOENE/beispiel_toene.py`, `TOENE/beispiel_toene_lied.py` | 2.0.0 |
| Puls | `PULS/nitbw_puls.py` | `PULS/beispiel_puls.py`, `PULS/beispiel_puls_bpm.py` | 1.0.0 |
| STEPPER | `STEPPER/nitbw_stepper.py` | `STEPPER/beispiel_stepper_uln.py`, `STEPPER/beispiel_stepper_dir.py` | 1.2.0 |
| GY61 | `GY61/nitbw_gy61.py` | `GY61/beispiel_gy61.py`, `GY61/beispiel_gy61_kalibrierung.py` | 1.0.0 |
| KY023 | `KY023/nitbw_ky023.py` | `KY023/beispiel_ky023.py`, `KY023/beispiel_ky023_richtung.py`, `KY023/beispiel_ky023_kalibrierung.py` | 1.0.0 |
| MPU6050 / MPU6500 | `MPU6050/nitbw_mpu6050.py` | `MPU6050/beispiel_mpu6050.py`, `MPU6050/beispiel_mpu6050_neigung.py`, `MPU6050/beispiel_mpu6050_chiperkennung.py` | 1.1.1 |
| HX711AD | `HX711AD/nitbw_hx711ad.py` | `HX711AD/beispiel_hx711ad.py`, `HX711AD/beispiel_hx711ad_kalibrierung.py` | 1.0.1 |
| ACS758 | `ACS758/nitbw_acs758.py` | `ACS758/beispiel_acs758.py`, `ACS758/beispiel_acs758_kalibrierung.py` | 1.0.0 |
| BH1750 | `BH1750/nitbw_bh1750.py` | `BH1750/beispiel_bh1750.py`, `BH1750/beispiel_bh1750_daemmerung.py` | 1.1.0 |
| BMP280 | `BMP280/nitbw_bmp280.py` | `BMP280/beispiel_bmp280.py`, `BMP280/beispiel_bmp280_hoehenmesser.py` | 1.0.0 |
| PID | `PID/nitbw_pid.py` | `PID/beispiel_pid.py`, `PID/beispiel_pid_vergleich.py`, `PID/beispiel_pid_zweipunkt.py`, `PID/beispiel_pid_temperatur.py`, `PID/beispiel_pid_reglerlab.py` | 1.0.0 |
| Motor | `MOTOR/nitbw_motor.py` | `MOTOR/beispiel_motor.py`, `MOTOR/beispiel_motor_fahrwerk.py`, `MOTOR/beispiel_motor_taster.py` | 1.0.0 |
| SDKarte | `SDKARTE/nitbw_sdkarte.py` | `SDKARTE/beispiel_sdkarte.py`, `SDKARTE/beispiel_sdkarte_datenlogger.py` | 1.0.0 |
| SCD30 / SCD40 / SCD41 | `SCD30/nitbw_scd30.py` | `SCD30/beispiel_scd30.py`, `SCD30/beispiel_scd30_ampel.py`, `SCD30/beispiel_scd30_erklaerung.py`, `SCD30/beispiel_scd41_einzelmessung.py` | 1.1.0 |

## Schnellstart-Muster

```python
# Beispiel LCD
from machine import I2C, Pin
from nitbw_lcd import LCD
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
lcd = LCD(i2c, addr=0x27)
lcd.print('Hallo NIT', 0, 0)
```

```python
# Beispiel OLED
from machine import I2C, Pin
from nitbw_oled import OLED
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
oled = OLED(i2c, chip='ssd1306')
oled.print('Hello', 0, 0)
oled.show()
```

```python
# Beispiel BME280
from machine import I2C, Pin
from nitbw_bme280 import BME280
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = BME280(i2c)
print(sensor.read_all())
```

```python
# Beispiel DS18B20
from machine import Pin
from nitbw_ds18b20 import DS18B20
sensor = DS18B20(Pin(4))
print("Temperatur: {:.2f} °C".format(sensor.messen()))
```

```python
# Beispiel TCS3200
from nitbw_tcs3200 import TCS3200
sensor = TCS3200(out=27, s2=14, s3=12, s0=26, s1=25)
sensor.set_frequenzskalierung(2)
print(sensor.dominante_farbe())
```

```python
# Beispiel AS7262
from machine import I2C, Pin
from nitbw_as7262 import AS7262
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = AS7262(i2c)
print(sensor.messen_roh())
```

```python
# Beispiel MLEARN
from nitbw_mlearn import MLearn
model = MLearn(k=3)
model.load_csv('iris.csv', separator=',', target=0)
model.train_knn()
print(model.predict_knn([5.1, 3.5, 1.4, 0.2]))
```

```python
# Beispiel MLEARN (Random Forest) mit AS7262-Farbdaten
from nitbw_mlearn import MLearn
model = MLearn(k=3)
model.load_csv('farben.csv', target=6)
model.train_forest(n_trees=5, max_depth=3)
print(model.predict_forest([52, 70, 151, 214, 210, 140]))
```

```python
# Beispiel MPU6050 / MPU6500 (Chip wird automatisch erkannt)
from machine import I2C, Pin
from nitbw_mpu6050 import MPU6050
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = MPU6050(i2c)
print(sensor.read_all())
```

```python
# Beispiel ACS758
from nitbw_acs758 import ACS758
sensor = ACS758(pin=34, variante='50B', vcc=5.0, teiler=2.0)
sensor.nullpunkt_kalibrieren(n=200)   # ohne Stromfluss
print("{:.3f} A".format(sensor.messen_a()))
```

```python
# Beispiel BH1750
from machine import I2C, Pin
from nitbw_bh1750 import BH1750
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = BH1750(i2c)
print("{:.1f} lx".format(sensor.read_lux()))
```

```python
# Beispiel BMP280
from machine import I2C, Pin
from nitbw_bmp280 import BMP280
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
sensor = BMP280(i2c)
print(sensor.read_all())
```

```python
# Beispiel SCD30 / SCD41 (CO2-Ampel; SCD30 braucht 50 kHz und langen Timeout wegen Clock-Stretching)
from machine import SoftI2C, Pin
from nitbw_scd30 import SCD
i2c = SoftI2C(scl=Pin(22), sda=Pin(21), freq=50000, timeout=200000)
sensor = SCD(i2c, chip='scd30')   # oder 'scd41'
co2, temperatur, feuchte = sensor.messen()
print("{:.0f} ppm -> {}".format(co2, sensor.ampel(co2)))
```

## Dokumentation je Bibliothek

- `LCD/README.md`
- `OLED/README.md`
- `BME280/README.md`
- `DS18B20/README.md`
- `COMPASS/README.md`
- `MLEARN/README.md`
- `MLEARN_IPAD/README.md`
- `RTC/README.md`
- `Servo/README.md`
- `ULTRASCHALL/README.md`
- `TOF/README.md`
- `TCS3200/README.md`
- `ESPNOW/README.md`
- `MQTT/README.md`
- `MP3/README.md`
- `INA219/README.md`
- `ADS1015/README.md`
- `AS7262/README.md`
- `NITON/README.md`
- `TOENE/README.md`
- `PULS/README.md`
- `STEPPER/README.md`
- `GY61/README.md`
- `KY023/README.md`
- `MPU6050/README.md`
- `HX711AD/README.md`
- `ACS758/README.md`
- `BH1750/README.md`
- `BMP280/README.md`
- `PID/README.md`
- `MOTOR/README.md`
- `SDKARTE/README.md`
- `SCD30/README.md`

## Lizenz

MIT-Lizenz, siehe zentrale Datei `LICENSE`.
