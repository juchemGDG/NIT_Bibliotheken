"""
NIT Bibliothek: MPU6050 - Beschleunigungssensor und Gyroskop (MPU6050/MPU6500)
Fuer ESP32 mit MicroPython

Version:    1.1.1
Autor:      Stephan Juchem, Peter Weber / nitbw
Lizenz:     MIT (siehe LICENSE)
Erstellt:   2026-06

Direkte Registeransteuerung nach InvenSense-Datenblatt ohne Fremdbibliotheken.
Unterstuetzt MPU6050 (WHO_AM_I = 0x68) und den weitgehend registerkompatiblen
MPU6500 (WHO_AM_I = 0x70); der Chiptyp wird beim Start automatisch erkannt.
Liefert Beschleunigung, Winkelgeschwindigkeit, Temperatur sowie
Lagewinkel (Pitch, Roll) und eine Gyroskop-Kalibrierung.
"""

from machine import I2C
from time import sleep_ms
import math


class MPU6050:
    """
    Liest Beschleunigung, Winkelgeschwindigkeit und Temperatur vom MPU6050/MPU6500 aus.

    Unterstuetzte Hardware:
    - InvenSense MPU-6050 (z. B. GY-521)
    - InvenSense MPU-6500 (z. B. GY-6500, viele "MPU6050"-Klone)

    Schnittstelle: I2C
    Standard-Adresse: 0x68 (AD0=LOW), alternativ 0x69 (AD0=HIGH)
    """

    # I2C-Adressen
    ADDRESS     = 0x68  # AD0-Pin LOW (Standard)
    ADDRESS_ALT = 0x69  # AD0-Pin HIGH

    # Register-Adressen
    REG_WHO_AM_I     = 0x75  # Chip-ID (0x68 oder 0x70)
    REG_PWR_MGMT_1   = 0x6B  # Power Management 1
    REG_PWR_MGMT_2   = 0x6C  # Power Management 2
    REG_SMPLRT_DIV   = 0x19  # Sample Rate Divider
    REG_CONFIG       = 0x1A  # Konfiguration (DLPF)
    REG_GYRO_CONFIG  = 0x1B  # Gyroskop-Konfiguration
    REG_ACCEL_CONFIG = 0x1C  # Beschleunigungssensor-Konfiguration
    REG_INT_ENABLE   = 0x38  # Interrupt Enable
    REG_INT_STATUS   = 0x3A  # Interrupt Status
    REG_ACCEL_XOUT_H = 0x3B  # Beschleunigungs-Rohdaten (Start, 6 Bytes)
    REG_TEMP_OUT_H   = 0x41  # Temperatur-Rohdaten (2 Bytes)
    REG_GYRO_XOUT_H  = 0x43  # Gyroskop-Rohdaten (Start, 6 Bytes)

    # Unterstuetzte Chip-IDs
    MPU6050_WHO_AM_I = 0x68
    MPU6500_WHO_AM_I = 0x70
    WHO_AM_I_VALUES  = (MPU6050_WHO_AM_I, MPU6500_WHO_AM_I)

    # Aus Kompatibilitaetsgruenden weiterhin vorhanden
    WHO_AM_I_VALUE = MPU6050_WHO_AM_I

    # Beschleunigungssensor Messbereiche (ACCEL_CONFIG, Bits 4-3)
    ACCEL_RANGE_2G  = 0x00  # +-2 g,  Empfindlichkeit: 16384 LSB/g
    ACCEL_RANGE_4G  = 0x01  # +-4 g,  Empfindlichkeit:  8192 LSB/g
    ACCEL_RANGE_8G  = 0x02  # +-8 g,  Empfindlichkeit:  4096 LSB/g
    ACCEL_RANGE_16G = 0x03  # +-16 g, Empfindlichkeit:  2048 LSB/g

    # Gyroskop Messbereiche (GYRO_CONFIG, Bits 4-3)
    GYRO_RANGE_250  = 0x00  # +-250  deg/s, Empfindlichkeit: 131.0 LSB/deg/s
    GYRO_RANGE_500  = 0x01  # +-500  deg/s, Empfindlichkeit:  65.5 LSB/deg/s
    GYRO_RANGE_1000 = 0x02  # +-1000 deg/s, Empfindlichkeit:  32.8 LSB/deg/s
    GYRO_RANGE_2000 = 0x03  # +-2000 deg/s, Empfindlichkeit:  16.4 LSB/deg/s

    # Digital Low-Pass Filter Bandbreiten (CONFIG, Bits 2-0)
    DLPF_260HZ = 0x00  # Kein Filter (Gyro: 256 Hz, Accel: 260 Hz)
    DLPF_184HZ = 0x01
    DLPF_94HZ  = 0x02
    DLPF_44HZ  = 0x03
    DLPF_21HZ  = 0x04
    DLPF_10HZ  = 0x05
    DLPF_5HZ   = 0x06

    # Taktquelle (PWR_MGMT_1, Bits 2-0)
    CLOCK_INTERNAL = 0x00  # Interner Oszillator
    CLOCK_GYRO_X   = 0x01  # PLL mit Gyroskop (empfohlen)
    CLOCK_GYRO_Y   = 0x02
    CLOCK_GYRO_Z   = 0x03

    # Empfindlichkeiten je Messbereich
    _ACCEL_SENSITIVITY = {
        ACCEL_RANGE_2G: 16384.0,
        ACCEL_RANGE_4G: 8192.0,
        ACCEL_RANGE_8G: 4096.0,
        ACCEL_RANGE_16G: 2048.0,
    }

    _GYRO_SENSITIVITY = {
        GYRO_RANGE_250: 131.0,
        GYRO_RANGE_500: 65.5,
        GYRO_RANGE_1000: 32.8,
        GYRO_RANGE_2000: 16.4,
    }

    def __init__(self, i2c, addr=ADDRESS):
        """
        Sensor initialisieren und Chiptyp erkennen.

        Args:
            i2c: Initialisiertes machine.I2C-Objekt
            addr: I2C-Adresse, normalerweise 0x68 oder 0x69

        Raises:
            RuntimeError: Wenn WHO_AM_I weder 0x68 (MPU6050) noch 0x70 (MPU6500) ist
        """
        self.i2c = i2c
        self.addr = addr

        self._accel_range = self.ACCEL_RANGE_2G
        self._gyro_range = self.GYRO_RANGE_250

        self.gyro_offset_x = 0.0
        self.gyro_offset_y = 0.0
        self.gyro_offset_z = 0.0

        # Chip-ID auslesen
        who = self._read_register(self.REG_WHO_AM_I)

        if who not in self.WHO_AM_I_VALUES:
            raise RuntimeError(
                "Unbekannter Sensor! "
                "WHO_AM_I: 0x{:02X}, erwartet: 0x68 oder 0x70".format(who)
            )

        self.chip_id = who

        if who == self.MPU6050_WHO_AM_I:
            self.chip_name = "MPU6050"
        else:
            self.chip_name = "MPU6500"

        print("{} erkannt, WHO_AM_I: 0x{:02X}".format(
            self.chip_name,
            self.chip_id
        ))

        self._initialize()

    # ------------------------------------------------------------------
    # Interne Hilfsmethoden
    # ------------------------------------------------------------------

    def _write_register(self, reg, value):
        self.i2c.writeto_mem(
            self.addr,
            reg,
            bytes([value & 0xFF])
        )

    def _read_register(self, reg):
        return self.i2c.readfrom_mem(
            self.addr,
            reg,
            1
        )[0]

    def _read_registers(self, reg, count):
        return self.i2c.readfrom_mem(
            self.addr,
            reg,
            count
        )

    def _to_signed16(self, data, offset=0):
        value = (data[offset] << 8) | data[offset + 1]

        if value >= 32768:
            value -= 65536

        return value

    def _temp_to_celsius(self, raw):
        """Temperatur-Rohwert je nach Chiptyp in Grad Celsius umrechnen."""
        if self.chip_id == self.MPU6500_WHO_AM_I:
            # MPU6500-Datenblatt: 333.87 LSB/degC, 0 LSB = 21 degC
            return raw / 333.87 + 21.0
        # MPU6050-Datenblatt: 340 LSB/degC, Offset 36.53 degC
        return raw / 340.0 + 36.53

    # ------------------------------------------------------------------
    # Initialisierung
    # ------------------------------------------------------------------

    def _initialize(self):
        """Sensor zuruecksetzen und Grundeinstellungen setzen."""

        # Software-Reset
        self._write_register(self.REG_PWR_MGMT_1, 0x80)
        sleep_ms(100)

        # Sleep-Modus verlassen und Gyroskop als Taktquelle verwenden
        self._write_register(
            self.REG_PWR_MGMT_1,
            self.CLOCK_GYRO_X
        )
        sleep_ms(10)

        # 100 Hz Abtastrate
        self._write_register(
            self.REG_SMPLRT_DIV,
            0x09
        )

        # Tiefpassfilter 44 Hz
        self._write_register(
            self.REG_CONFIG,
            self.DLPF_44HZ
        )

        # Standardmessbereiche setzen
        self._write_register(
            self.REG_GYRO_CONFIG,
            self._gyro_range << 3
        )

        self._write_register(
            self.REG_ACCEL_CONFIG,
            self._accel_range << 3
        )

        sleep_ms(10)

    # ------------------------------------------------------------------
    # Konfiguration
    # ------------------------------------------------------------------

    def set_accel_range(self, range_val):
        """
        Beschleunigungsmessbereich setzen.

        Moegliche Werte:
            ACCEL_RANGE_2G
            ACCEL_RANGE_4G
            ACCEL_RANGE_8G
            ACCEL_RANGE_16G
        """
        if range_val not in self._ACCEL_SENSITIVITY:
            raise ValueError("Ungueltiger Beschleunigungsbereich")

        self._accel_range = range_val

        self._write_register(
            self.REG_ACCEL_CONFIG,
            range_val << 3
        )

    def set_gyro_range(self, range_val):
        """
        Gyroskopmessbereich setzen.

        Moegliche Werte:
            GYRO_RANGE_250
            GYRO_RANGE_500
            GYRO_RANGE_1000
            GYRO_RANGE_2000
        """
        if range_val not in self._GYRO_SENSITIVITY:
            raise ValueError("Ungueltiger Gyroskopbereich")

        self._gyro_range = range_val

        self._write_register(
            self.REG_GYRO_CONFIG,
            range_val << 3
        )

    def set_dlpf(self, dlpf):
        """
        Digitalen Tiefpassfilter setzen.

        Hinweis MPU6500: Das Register CONFIG wirkt dort nur auf das
        Gyroskop. Der Beschleunigungssensor hat ein eigenes Filterregister.
        """
        if dlpf < 0 or dlpf > 6:
            raise ValueError("Ungueltiger DLPF-Wert")

        config = self._read_register(self.REG_CONFIG)

        self._write_register(
            self.REG_CONFIG,
            (config & 0xF8) | (dlpf & 0x07)
        )

    def set_sample_rate_divider(self, divider):
        """
        Abtastrate einstellen.

        Bei aktiviertem DLPF gilt:
            Abtastrate = 1000 / (1 + divider)
        """
        if divider < 0 or divider > 255:
            raise ValueError("Divider muss zwischen 0 und 255 liegen")

        self._write_register(
            self.REG_SMPLRT_DIV,
            divider
        )

    # ------------------------------------------------------------------
    # Rohdaten
    # ------------------------------------------------------------------

    def read_accel_raw(self):
        """Beschleunigungs-Rohdaten als (x, y, z) zurueckgeben."""
        data = self._read_registers(
            self.REG_ACCEL_XOUT_H,
            6
        )

        return (
            self._to_signed16(data, 0),
            self._to_signed16(data, 2),
            self._to_signed16(data, 4),
        )

    def read_gyro_raw(self):
        """Gyroskop-Rohdaten als (x, y, z) zurueckgeben."""
        data = self._read_registers(
            self.REG_GYRO_XOUT_H,
            6
        )

        return (
            self._to_signed16(data, 0),
            self._to_signed16(data, 2),
            self._to_signed16(data, 4),
        )

    def read_temp_raw(self):
        """Temperatur-Rohwert zurueckgeben."""
        data = self._read_registers(
            self.REG_TEMP_OUT_H,
            2
        )

        return self._to_signed16(data, 0)

    # ------------------------------------------------------------------
    # Skalierte Messwerte
    # ------------------------------------------------------------------

    def read_accel(self):
        """
        Beschleunigung in g zurueckgeben.

        Rueckgabe:
            (ax, ay, az)
        """
        x, y, z = self.read_accel_raw()

        sensitivity = self._ACCEL_SENSITIVITY[
            self._accel_range
        ]

        return (
            x / sensitivity,
            y / sensitivity,
            z / sensitivity
        )

    def read_accel_ms2(self):
        """Beschleunigung in m/s^2 zurueckgeben."""
        ax, ay, az = self.read_accel()

        return (
            ax * 9.81,
            ay * 9.81,
            az * 9.81
        )

    def read_gyro(self):
        """
        Winkelgeschwindigkeit in Grad pro Sekunde zurueckgeben.
        """
        x, y, z = self.read_gyro_raw()

        sensitivity = self._GYRO_SENSITIVITY[
            self._gyro_range
        ]

        return (
            x / sensitivity - self.gyro_offset_x,
            y / sensitivity - self.gyro_offset_y,
            z / sensitivity - self.gyro_offset_z
        )

    def read_temperature(self):
        """
        Temperatur des Sensorchips in Grad Celsius zurueckgeben.
        """
        return self._temp_to_celsius(self.read_temp_raw())

    def read_all(self):
        """
        Alle Messwerte zurueckgeben.

        Rueckgabe-Dictionary:
            ax, ay, az: Beschleunigung in g
            gx, gy, gz: Winkelgeschwindigkeit in Grad/s
            temp: Temperatur in Grad Celsius
        """
        data = self._read_registers(
            self.REG_ACCEL_XOUT_H,
            14
        )

        accel_sensitivity = self._ACCEL_SENSITIVITY[
            self._accel_range
        ]

        gyro_sensitivity = self._GYRO_SENSITIVITY[
            self._gyro_range
        ]

        ax = self._to_signed16(data, 0)
        ay = self._to_signed16(data, 2)
        az = self._to_signed16(data, 4)

        temp = self._to_signed16(data, 6)

        gx = self._to_signed16(data, 8)
        gy = self._to_signed16(data, 10)
        gz = self._to_signed16(data, 12)

        return {
            "ax": ax / accel_sensitivity,
            "ay": ay / accel_sensitivity,
            "az": az / accel_sensitivity,

            "gx": gx / gyro_sensitivity - self.gyro_offset_x,
            "gy": gy / gyro_sensitivity - self.gyro_offset_y,
            "gz": gz / gyro_sensitivity - self.gyro_offset_z,

            "temp": self._temp_to_celsius(temp)
        }

    # ------------------------------------------------------------------
    # Lagewinkel
    # ------------------------------------------------------------------

    def read_pitch(self):
        """Pitch-Winkel in Grad zurueckgeben."""
        ax, ay, az = self.read_accel()

        return math.degrees(
            math.atan2(
                -ax,
                math.sqrt(ay * ay + az * az)
            )
        )

    def read_roll(self):
        """Roll-Winkel in Grad zurueckgeben."""
        ax, ay, az = self.read_accel()

        return math.degrees(
            math.atan2(ay, az)
        )

    def read_pitch_roll(self):
        """Pitch und Roll als Tupel zurueckgeben."""
        ax, ay, az = self.read_accel()

        pitch = math.degrees(
            math.atan2(
                -ax,
                math.sqrt(ay * ay + az * az)
            )
        )

        roll = math.degrees(
            math.atan2(ay, az)
        )

        return pitch, roll

    def read_tilt_angle(self):
        """
        Gesamte Neigung gegenueber der Waagerechten zurueckgeben.
        """
        ax, ay, az = self.read_accel()

        magnitude = math.sqrt(
            ax * ax +
            ay * ay +
            az * az
        )

        if magnitude < 0.001:
            return 0.0

        cos_value = abs(az) / magnitude

        if cos_value > 1.0:
            cos_value = 1.0

        return math.degrees(
            math.acos(cos_value)
        )

    def is_level(self, threshold=5.0):
        """Pruefen, ob der Sensor ungefaehr waagerecht liegt."""
        return self.read_tilt_angle() <= threshold

    def read_orientation_text(self):
        """Lage des Sensors als Text zurueckgeben."""
        tilt = self.read_tilt_angle()

        if tilt <= 15:
            return "waagerecht"
        elif tilt <= 45:
            return "leicht geneigt"
        elif tilt <= 75:
            return "stark geneigt"
        else:
            return "hochkant"

    # ------------------------------------------------------------------
    # Gyroskop-Kalibrierung
    # ------------------------------------------------------------------

    def calibrate_gyro(self, samples=200):
        """
        Gyroskop kalibrieren.

        Der Sensor muss waehrenddessen vollkommen ruhig liegen.
        """
        if samples <= 0:
            raise ValueError(
                "Die Anzahl der Messungen muss groesser als 0 sein"
            )

        print(
            "Gyroskop kalibrieren ({} Messungen)...".format(
                samples
            )
        )
        print("Sensor ruhig und bewegungslos halten!")

        self.gyro_offset_x = 0.0
        self.gyro_offset_y = 0.0
        self.gyro_offset_z = 0.0

        sum_x = 0.0
        sum_y = 0.0
        sum_z = 0.0

        sensitivity = self._GYRO_SENSITIVITY[
            self._gyro_range
        ]

        for _ in range(samples):
            x, y, z = self.read_gyro_raw()

            sum_x += x / sensitivity
            sum_y += y / sensitivity
            sum_z += z / sensitivity

            sleep_ms(5)

        self.gyro_offset_x = sum_x / samples
        self.gyro_offset_y = sum_y / samples
        self.gyro_offset_z = sum_z / samples

        print("Kalibrierung abgeschlossen!")
        print(
            "Offsets: X={:.3f}, Y={:.3f}, Z={:.3f} deg/s".format(
                self.gyro_offset_x,
                self.gyro_offset_y,
                self.gyro_offset_z
            )
        )

    def set_gyro_offset(self, offset_x, offset_y, offset_z):
        """Gyroskop-Offsets manuell setzen."""
        self.gyro_offset_x = offset_x
        self.gyro_offset_y = offset_y
        self.gyro_offset_z = offset_z

    # ------------------------------------------------------------------
    # Energieverwaltung
    # ------------------------------------------------------------------

    def sleep(self):
        """Sensor in den Sleep-Modus versetzen."""
        value = self._read_register(
            self.REG_PWR_MGMT_1
        )

        self._write_register(
            self.REG_PWR_MGMT_1,
            value | 0x40
        )

    def wake(self):
        """Sensor aus dem Sleep-Modus aufwecken."""
        value = self._read_register(
            self.REG_PWR_MGMT_1
        )

        self._write_register(
            self.REG_PWR_MGMT_1,
            value & 0xBF
        )

        sleep_ms(10)

    def reset(self):
        """Sensor zuruecksetzen und neu initialisieren."""
        self._initialize()

    # ------------------------------------------------------------------
    # Diagnose
    # ------------------------------------------------------------------

    def get_who_am_i(self):
        """WHO_AM_I-Wert des Sensors zurueckgeben (0x68 oder 0x70)."""
        return self._read_register(
            self.REG_WHO_AM_I
        )

    def is_available(self):
        """
        Pruefen, ob ein MPU6050 oder MPU6500 erreichbar ist.
        """
        try:
            return self.get_who_am_i() in self.WHO_AM_I_VALUES
        except OSError:
            return False

    def __str__(self):
        """Aktuelle Messwerte als Text zurueckgeben."""
        try:
            data = self.read_all()

            return (
                "{} @ 0x{:02X}: "
                "a=({:.2f},{:.2f},{:.2f})g "
                "g=({:.1f},{:.1f},{:.1f})deg/s "
                "T={:.1f}C"
            ).format(
                self.chip_name,
                self.addr,
                data["ax"],
                data["ay"],
                data["az"],
                data["gx"],
                data["gy"],
                data["gz"],
                data["temp"]
            )

        except Exception:
            return "{} @ 0x{:02X}".format(
                self.chip_name,
                self.addr
            )
