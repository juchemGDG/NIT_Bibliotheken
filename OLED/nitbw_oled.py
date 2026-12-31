"""
NIT Bibliothek: OLED - Grafiktreiber fuer SSD1306 und SH1106 Displays
Fuer ESP32 mit MicroPython

Version:    1.7.0
Autor:      Stephan Juchem, Volker Rust / nitbw
Lizenz:     MIT (siehe LICENSE)
Erstellt:   2026-03

Umfangreiche Grafikfunktionen inkl. Text, Linien, Kreise, Balkenanzeigen,
Boxplots fuer Messreihen (boxplot),
Bitmap-/SVG-Anzeige (show_image, draw_image, show_svg, draw_svg).

Merkregel: draw_... und print() schreiben nur in den Puffer (danach show()),
show_... uebertraegt das Bild sofort auf das Display.
Treiber und Fontdaten sind direkt im Modul enthalten, ohne externe Abhaengigkeiten.
"""

from machine import I2C
import time
import framebuf

# Integrierte serifenfreie 5x7 Bitmap-Font
FONT_SANS_WIDTH = 5
FONT_SANS_HEIGHT = 7
FONT_SANS = {
    ' ': ('00000', '00000', '00000', '00000', '00000', '00000', '00000'),
    '.': ('00000', '00000', '00000', '00000', '00000', '01100', '01100'),
    ',': ('00000', '00000', '00000', '00000', '00110', '00110', '01100'),
    ':': ('00000', '01100', '01100', '00000', '01100', '01100', '00000'),
    '-': ('00000', '00000', '00000', '11111', '00000', '00000', '00000'),
    '!': ('00100', '00100', '00100', '00100', '00100', '00000', '00100'),
    '?': ('01110', '10001', '00001', '00010', '00100', '00000', '00100'),
    '/': ('00001', '00010', '00100', '01000', '10000', '00000', '00000'),
    '(': ('00010', '00100', '01000', '01000', '01000', '00100', '00010'),
    ')': ('01000', '00100', '00010', '00010', '00010', '00100', '01000'),
    '+': ('00000', '00100', '00100', '11111', '00100', '00100', '00000'),
    '*': ('00000', '10101', '01110', '11111', '01110', '10101', '00000'),
    '$': ('00100', '01111', '10100', '01110', '00101', '11110', '00100'),
    '%': ('10001', '00010', '00100', '01000', '10001', '00000', '00000'),
    '&': ('01100', '10010', '10100', '01000', '10101', '10010', '01101'),
    '°': ('00100', '01010', '00100', '00000', '00000', '00000', '00000'),
    '€': ('00111', '01000', '11110', '01000', '11110', '01000', '00111'),
    '0': ('01110', '10001', '10011', '10101', '11001', '10001', '01110'),
    '1': ('00100', '01100', '00100', '00100', '00100', '00100', '01110'),
    '2': ('01110', '10001', '00001', '00010', '00100', '01000', '11111'),
    '3': ('11110', '00001', '00001', '01110', '00001', '00001', '11110'),
    '4': ('00010', '00110', '01010', '10010', '11111', '00010', '00010'),
    '5': ('11111', '10000', '10000', '11110', '00001', '00001', '11110'),
    '6': ('01110', '10000', '10000', '11110', '10001', '10001', '01110'),
    '7': ('11111', '00001', '00010', '00100', '01000', '01000', '01000'),
    '8': ('01110', '10001', '10001', '01110', '10001', '10001', '01110'),
    '9': ('01110', '10001', '10001', '01111', '00001', '00001', '01110'),
    'A': ('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
    'B': ('11110', '10001', '10001', '11110', '10001', '10001', '11110'),
    'C': ('01111', '10000', '10000', '10000', '10000', '10000', '01111'),
    'D': ('11110', '10001', '10001', '10001', '10001', '10001', '11110'),
    'E': ('11111', '10000', '10000', '11110', '10000', '10000', '11111'),
    'F': ('11111', '10000', '10000', '11110', '10000', '10000', '10000'),
    'G': ('01111', '10000', '10000', '10111', '10001', '10001', '01111'),
    'H': ('10001', '10001', '10001', '11111', '10001', '10001', '10001'),
    'I': ('01110', '00100', '00100', '00100', '00100', '00100', '01110'),
    'J': ('00001', '00001', '00001', '00001', '10001', '10001', '01110'),
    'K': ('10001', '10010', '10100', '11000', '10100', '10010', '10001'),
    'L': ('10000', '10000', '10000', '10000', '10000', '10000', '11111'),
    'M': ('10001', '11011', '10101', '10101', '10001', '10001', '10001'),
    'N': ('10001', '10001', '11001', '10101', '10011', '10001', '10001'),
    'O': ('01110', '10001', '10001', '10001', '10001', '10001', '01110'),
    'P': ('11110', '10001', '10001', '11110', '10000', '10000', '10000'),
    'Q': ('01110', '10001', '10001', '10001', '10101', '10010', '01101'),
    'R': ('11110', '10001', '10001', '11110', '10100', '10010', '10001'),
    'S': ('01111', '10000', '10000', '01110', '00001', '00001', '11110'),
    'T': ('11111', '00100', '00100', '00100', '00100', '00100', '00100'),
    'U': ('10001', '10001', '10001', '10001', '10001', '10001', '01110'),
    'V': ('10001', '10001', '10001', '10001', '10001', '01010', '00100'),
    'W': ('10001', '10001', '10001', '10101', '10101', '11011', '10001'),
    'X': ('10001', '10001', '01010', '00100', '01010', '10001', '10001'),
    'Y': ('10001', '10001', '01010', '00100', '00100', '00100', '00100'),
    'Z': ('11111', '00001', '00010', '00100', '01000', '10000', '11111'),
    'Ä': ('01010', '00000', '01110', '10001', '11111', '10001', '10001'),
    'Ö': ('01010', '00000', '01110', '10001', '10001', '10001', '01110'),
    'Ü': ('01010', '00000', '10001', '10001', '10001', '10001', '01110'),
    'a': ('00000', '00000', '01110', '00001', '01111', '10001', '01111'),
    'b': ('10000', '10000', '11110', '10001', '10001', '10001', '11110'),
    'c': ('00000', '00000', '01111', '10000', '10000', '10000', '01111'),
    'd': ('00001', '00001', '01111', '10001', '10001', '10001', '01111'),
    'e': ('00000', '00000', '01110', '10001', '11111', '10000', '01111'),
    'f': ('00110', '01000', '11110', '01000', '01000', '01000', '01000'),
    'g': ('00000', '00000', '01111', '10001', '10001', '01111', '00001'),
    'h': ('10000', '10000', '11110', '10001', '10001', '10001', '10001'),
    'i': ('00100', '00000', '00100', '00100', '00100', '00100', '00110'),
    'j': ('00010', '00000', '00010', '00010', '00010', '10010', '01100'),
    'k': ('10000', '10000', '10010', '10100', '11000', '10100', '10010'),
    'l': ('00100', '00100', '00100', '00100', '00100', '00100', '00110'),
    'm': ('00000', '00000', '11010', '10101', '10101', '10001', '10001'),
    'n': ('00000', '00000', '11110', '10001', '10001', '10001', '10001'),
    'o': ('00000', '00000', '01110', '10001', '10001', '10001', '01110'),
    'p': ('00000', '00000', '11110', '10001', '10001', '11110', '10000'),
    'q': ('00000', '00000', '01111', '10001', '10001', '01111', '00001'),
    'r': ('00000', '00000', '11110', '10001', '10000', '10000', '10000'),
    's': ('00000', '00000', '01111', '10000', '01110', '00001', '11110'),
    't': ('00100', '00100', '01110', '00100', '00100', '00100', '00011'),
    'u': ('00000', '00000', '10001', '10001', '10001', '10001', '01111'),
    'v': ('00000', '00000', '10001', '10001', '10001', '01010', '00100'),
    'w': ('00000', '00000', '10001', '10101', '10101', '10101', '01010'),
    'x': ('00000', '00000', '10001', '01010', '00100', '01010', '10001'),
    'y': ('00000', '00000', '10001', '10001', '10001', '01111', '00001'),
    'z': ('00000', '00000', '11111', '00010', '00100', '01000', '11111'),
    'ä': ('01010', '00000', '01110', '00001', '01111', '10001', '01111'),
    'ö': ('01010', '00000', '01110', '10001', '10001', '10001', '01110'),
    'ü': ('01010', '00000', '10001', '10001', '10001', '10001', '01111'),
    'ß': ('01110', '10001', '10010', '10100', '10010', '10001', '10110'),
}


# SSD1306/SH1106 Register-Befehle
# Fundamental Commands
SET_CONTRAST = 0x81
SET_ENTIRE_ON = 0xA4
SET_NORM_INV = 0xA6
SET_DISP = 0xAE
SET_MEM_ADDR = 0x20
SET_COL_ADDR = 0x21
SET_PAGE_ADDR = 0x22
SET_DISP_START_LINE = 0x40
SET_SEG_REMAP = 0xA0
SET_MUX_RATIO = 0xA8
SET_COM_OUT_DIR = 0xC0
SET_DISP_OFFSET = 0xD3
SET_COM_PIN_CFG = 0xDA
SET_DISP_CLK_DIV = 0xD5
SET_PRECHARGE = 0xD9
SET_VCOM_DESEL = 0xDB
SET_CHARGE_PUMP = 0x8D


class DisplayDriver:
    """Basis-Treiber für SSD1306 und SH1106"""
    
    def __init__(self, width, height, i2c, addr=0x3c):
        self.i2c = i2c
        self.addr = addr
        self.width = width
        self.height = height
        self.pages = self.height // 8
        self.buffer = bytearray(self.pages * self.width)
        self.framebuf = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.MONO_VLSB)
        self.poweron()
        self.init_display()
    
    def init_display(self):
        """Initialisiert das Display - muss in Unterklasse implementiert werden"""
        pass
    
    def poweroff(self):
        """Schaltet das Display aus"""
        self.write_cmd(SET_DISP | 0x00)
    
    def poweron(self):
        """Schaltet das Display ein"""
        self.write_cmd(SET_DISP | 0x01)
    
    def contrast(self, contrast):
        """Setzt den Kontrast (0-255)"""
        self.write_cmd(SET_CONTRAST)
        self.write_cmd(contrast)
    
    def invert(self, invert):
        """Invertiert die Anzeige"""
        self.write_cmd(SET_NORM_INV | (invert & 1))
    
    def write_cmd(self, cmd):
        """Sendet einen Befehl an das Display"""
        self.i2c.writeto(self.addr, bytearray([0x80, cmd]))
    
    def write_data(self, buf):
        """Sendet Daten an das Display"""
        self.i2c.writeto(self.addr, b'\x40' + buf)
    
    def show(self):
        """Aktualisiert das Display - muss in Unterklasse implementiert werden"""
        pass
    
    # FrameBuffer-Methoden delegieren
    def fill(self, col):
        self.framebuf.fill(col)
    
    def pixel(self, x, y, col=None):
        if col is None:
            return self.framebuf.pixel(x, y)
        self.framebuf.pixel(x, y, col)
    
    def hline(self, x, y, w, col):
        self.framebuf.hline(x, y, w, col)
    
    def vline(self, x, y, h, col):
        self.framebuf.vline(x, y, h, col)
    
    def line(self, x1, y1, x2, y2, col):
        self.framebuf.line(x1, y1, x2, y2, col)
    
    def rect(self, x, y, w, h, col):
        self.framebuf.rect(x, y, w, h, col)
    
    def fill_rect(self, x, y, w, h, col):
        self.framebuf.fill_rect(x, y, w, h, col)
    
    def text(self, string, x, y, col=1):
        self.framebuf.text(string, x, y, col)
    
    def blit(self, fbuf, x, y):
        self.framebuf.blit(fbuf, x, y)
    
    def scroll(self, dx, dy):
        self.framebuf.scroll(dx, dy)


class SSD1306(DisplayDriver):
    """SSD1306 OLED Treiber"""
    
    def init_display(self):
        """Initialisiert das SSD1306 Display"""
        for cmd in (
            SET_DISP | 0x00,  # Display aus
            SET_MEM_ADDR, 0x00,  # Horizontal addressing mode
            SET_DISP_START_LINE | 0x00,
            SET_SEG_REMAP | 0x01,  # Column addr 127 mapped to SEG0
            SET_MUX_RATIO, self.height - 1,
            SET_COM_OUT_DIR | 0x08,  # Scan from COM[N-1] to COM0
            SET_DISP_OFFSET, 0x00,
            SET_COM_PIN_CFG, 0x12 if self.height == 64 else 0x02,
            SET_DISP_CLK_DIV, 0x80,
            SET_PRECHARGE, 0xF1,
            SET_VCOM_DESEL, 0x30,
            SET_CONTRAST, 0xFF,
            SET_ENTIRE_ON,  # Output follows RAM contents
            SET_NORM_INV,  # Not inverted
            SET_CHARGE_PUMP, 0x14,  # Enable charge pump
            SET_DISP | 0x01  # Display ein
        ):
            self.write_cmd(cmd)
        self.fill(0)
        self.show()
    
    def show(self):
        """Sendet den Framebuffer an das Display"""
        self.write_cmd(SET_COL_ADDR)
        self.write_cmd(0)
        self.write_cmd(self.width - 1)
        self.write_cmd(SET_PAGE_ADDR)
        self.write_cmd(0)
        self.write_cmd(self.pages - 1)
        self.write_data(self.buffer)


class SH1106(DisplayDriver):
    """SH1106 OLED Treiber"""
    
    def init_display(self):
        """Initialisiert das SH1106 Display"""
        for cmd in (
            SET_DISP | 0x00,  # Display aus
            SET_DISP_START_LINE | 0x00,
            SET_SEG_REMAP | 0x01,  # Column addr 127 mapped to SEG0
            SET_MUX_RATIO, self.height - 1,
            SET_COM_OUT_DIR | 0x08,  # Scan from COM[N-1] to COM0
            SET_DISP_OFFSET, 0x00,
            SET_COM_PIN_CFG, 0x12 if self.height == 64 else 0x02,
            SET_DISP_CLK_DIV, 0x80,
            SET_PRECHARGE, 0x22,
            SET_VCOM_DESEL, 0x35,
            SET_CONTRAST, 0xFF,
            SET_ENTIRE_ON,  # Output follows RAM contents
            SET_NORM_INV,  # Not inverted
            0xAD, 0x8B,  # Enable charge pump (SH1106-spezifisch)
            SET_DISP | 0x01  # Display ein
        ):
            self.write_cmd(cmd)
        self.fill(0)
        self.show()
    
    def show(self):
        """Sendet den Framebuffer an das Display (page by page für SH1106)"""
        for page in range(self.pages):
            # Setze Spaltenadresse (SH1106 hat einen Offset von 2)
            self.write_cmd(0x02 & 0x0F)  # Lower column address
            self.write_cmd(0x10 | (0x02 >> 4))  # Higher column address
            # Setze Page-Adresse
            self.write_cmd(0xB0 | page)
            # Sende Daten für diese Page
            start = page * self.width
            end = start + self.width
            self.write_data(self.buffer[start:end])

class OLED:
    """
    Stellt eine einfache API fuer Text- und Grafikdarstellung auf OLED bereit.

    Unterstuetzte Hardware:
    - SSD1306 OLED 128x64 und 128x32
    - SH1106 OLED 128x64 und 128x32

    Schnittstelle: I2C
    """

    # INIT Logo als Binärdaten im MONO_VLSB Format (128x64 Pixel)
    # Zeigt "INIT" Text zentriert auf dem Display
    LOGO_PBM = (
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0'
        b'\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0'
        b'\xe0\xe0\xe0\xf0\xf0\xf0\xf0\xf0\xf0\xf0\xf0\x70\x30\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x3f\xff\xff\xff\xff\xff\xff\xff\xff\xff\x07\x07\x07\x03\x03\x03'
        b'\x03\x03\x03\xc3\xc3\xc3\xc3\xc3\xc3\xc1\xc1\xc1\xc1\xc1\xc1\xc1'
        b'\x81\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xc0'
        b'\xc0\xc0\xc0\xe0\xe0\xe0\xe0\xe0\xe0\x60\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xf0\xf0\xf0\x70'
        b'\x70\x60\x00\x00\x00\x00\x00\x00\xf0\xf0\xf0\xf0\xf0\xf0\xf0\xf0'
        b'\xf0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0'
        b'\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\xe0\x00\x00\x00\x00\x00'
        b'\x00\xff\xff\xff\xff\xff\xff\xff\xff\xff\xfc\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\xff\xff\xff\xff\xff\xff\xff\xff\xff\x1f\x3f\xff\xff'
        b'\xff\xff\xfe\xfc\xf8\xf0\xe0\xc0\x80\x00\x00\x00\x80\xf8\xff\xff'
        b'\xff\xff\xff\xff\xff\xff\x7f\x1f\x03\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\xc0\xff\xff\xff\xff\xff\xff\xff\x3f\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x01\x01\x01\x01\x01\x01\x01\x03'
        b'\x03\xff\xff\xff\xff\xff\xff\xff\xff\xff\x83\x03\x03\x03\x03\x03'
        b'\x03\x03\x03\x03\x03\x03\x03\x03\x03\x03\x00\x00\x00\x00\x00\x00'
        b'\x00\x03\x07\x03\x03\x03\x03\x03\x03\x01\x01\x00\x00\x00\x00\x00'
        b'\x00\x00\xfc\xff\xff\xff\xff\xff\xff\xff\xff\xff\xfc\x00\x00\x01'
        b'\x07\x0f\x1f\x7f\xff\xff\xff\xff\xff\xfe\xfc\xfc\xff\xff\xff\xff'
        b'\xff\xff\xff\x7f\x1f\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\xff\xff\xff\xff\xff\xff\xff\x3f\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x80\xfe\xfe\xfe\xfc\xfc\xfc\xfc\xfc\x1c'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x03\x03\x03\x03\x07\x07\x07\x07\x07\x07\x0f\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x03\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07'
        b'\x07\x07\x03\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\xc0\xc0\xc0\xc0\xc0\xc0\xc0\xc0'
        b'\xc0\xc7\xc7\xc7\xc7\xc7\xc7\xc7\xc7\xc7\xc7\xc0\xc0\xc0\xc0\xc0'
        b'\xc0\xc0\xc0\xc0\xc0\xc0\xff\xff\xff\xff\xff\xff\xff\x7f\x03\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x08\x0e\x0f\x0f\x0f\x0f\x0f\x0f\x0f\x0f\x0f'
        b'\x0f\x0f\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07'
        b'\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x07\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
    )
    
    def __init__(self, i2c, chip='ssd1306', enabled=True, addr=0x3c, logo=True, width=128, height=64):
        """
        Initialisiert das OLED Display
        
        Args:
            i2c: Initialisiertes I2C Bus Objekt (machine.I2C)
            chip: 'ssd1306' oder 'sh1106' (Standard: 'ssd1306')
            enabled: True um Display zu aktivieren, False um zu deaktivieren
            addr: I2C Adresse des Displays (Standard: 0x3c)
            logo: True zeigt das Startlogo, False deaktiviert es (Standard: True)
            width: Displaybreite in Pixeln (Standard: 128)
            height: Displayhoehe in Pixeln (Standard: 64)
        """
        self.width = int(width)
        self.height = int(height)
        self.enabled = enabled
        self.chip = chip.lower()
        self.logo = bool(logo)
        self.i2c = i2c

        if (self.width, self.height) not in ((128, 64), (128, 32)):
            raise ValueError('Unterstuetzte Aufloesungen: 128x64 oder 128x32')
        
        if not self.enabled:
            self.display = None
            return

        if not isinstance(self.i2c, I2C):
            raise TypeError("i2c muss ein initialisiertes machine.I2C Objekt sein")
        
        # Display-Treiber initialisieren
        if self.chip == 'sh1106':
            self.display = SH1106(self.width, self.height, self.i2c, addr=addr)
        else:
            self.display = SSD1306(self.width, self.height, self.i2c, addr=addr)
        
        # Logo beim Start anzeigen
        if self.logo:
            self._show_logo()
    
    def _show_logo(self):
        """Zeigt das INIT Logo für 2 Sekunden"""
        if not self.enabled:
            return
        
        # Option 1: Logo aus Binärdaten laden
        if len(self.LOGO_PBM) == self.width * self.height // 8:
            fb = framebuf.FrameBuffer(bytearray(self.LOGO_PBM), self.width, self.height, framebuf.MONO_VLSB)
            self.display.blit(fb, 0, 0)
        else:
            # Option 2: Als Text zeichnen (Fallback)
            self.display.fill(0)
            # "INIT" zentriert anzeigen (Großbuchstaben, 8x8 Font)
            text = "INIT"
            text_width = len(text) * 8
            x = (self.width - text_width) // 2
            y = (self.height - 8) // 2
            self.display.text(text, x, y, 1)
        
        self.display.show()
        time.sleep(2)
        self.clear()
        self.show()
    
    def _draw_glyph(self, glyph, x, y, scale=1, color=1):
        """Zeichnet eine Bitmap-Glyphe auf den Display-Buffer."""
        for row, row_bits in enumerate(glyph):
            for col, bit in enumerate(row_bits):
                if bit != '1':
                    continue
                px = x + col * scale
                py = y + row * scale
                if scale == 1:
                    if 0 <= px < self.width and 0 <= py < self.height:
                        self.display.pixel(px, py, color)
                    continue
                self.display.fill_rect(px, py, scale, scale, color)

    def _draw_text_with_font(self, text, x, y, font_map, font_width, font_height, scale=1, color=1):
        """Zeichnet Text mit externer Bitmap-Font."""
        cursor_x = x
        cursor_y = y
        spacing = scale

        for ch in str(text):
            if ch == '\n':
                cursor_x = x
                cursor_y += (font_height + 1) * scale
                continue

            glyph = font_map.get(ch)
            if glyph is None:
                glyph = font_map.get(' ')

            if glyph is not None:
                self._draw_glyph(glyph, cursor_x, cursor_y, scale=scale, color=color)
            cursor_x += font_width * scale + spacing

    def print(self, string, x=0, y=0, font='serif', scale=1, color=1):
        """
        Gibt Text auf dem Display aus
        
        Args:
            string: Der anzuzeigende Text
            x: X-Position (Standard: 0)
            y: Y-Position (Standard: 0)
            font: 'sans' (serifenlos) oder 'serif' (Systemschriftart, Standard: 'serif')
            scale: Vergrößerung für die Sans-Font (Standard: 1)
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return

        font_name = str(font).lower()
        if scale < 1:
            scale = 1

        if font_name == 'sans' and FONT_SANS is not None:
            self._draw_text_with_font(str(string), x, y, FONT_SANS, FONT_SANS_WIDTH, FONT_SANS_HEIGHT, scale=scale, color=color)
        else:
            # Standard: MicroPython 8x8 Systemschriftart
            self.display.text(str(string), x, y, color)
    
    def pixel(self, x, y, color=1):
        """
        Setzt einen einzelnen Pixel
        
        Args:
            x: X-Position
            y: Y-Position
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        self.display.pixel(x, y, color)
    
    def draw_rect(self, x1, y1, b, h, color=1):
        """
        Zeichnet einen Rechteck-Umriss
        
        Args:
            x1: X-Position der oberen linken Ecke
            y1: Y-Position der oberen linken Ecke
            b: Breite
            h: Höhe
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        self.display.rect(x1, y1, b, h, color)
    
    def fill_rect(self, x1, y1, b, h, color=1):
        """
        Zeichnet ein gefülltes Rechteck
        
        Args:
            x1: X-Position der oberen linken Ecke
            y1: Y-Position der oberen linken Ecke
            b: Breite
            h: Höhe
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        self.display.fill_rect(x1, y1, b, h, color)
    
    def draw_circle(self, x, y, r, color=1):
        """
        Zeichnet einen Kreis-Umriss (Bresenham-Algorithmus)
        
        Args:
            x: X-Position des Mittelpunkts
            y: Y-Position des Mittelpunkts
            r: Radius
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        # Bresenham-Kreis-Algorithmus
        x_pos = 0
        y_pos = r
        d = 3 - 2 * r
        
        self._draw_circle_points(x, y, x_pos, y_pos, color)
        
        while y_pos >= x_pos:
            x_pos += 1
            if d > 0:
                y_pos -= 1
                d = d + 4 * (x_pos - y_pos) + 10
            else:
                d = d + 4 * x_pos + 6
            self._draw_circle_points(x, y, x_pos, y_pos, color)
    
    def fill_circle(self, x, y, r, color=1):
        """
        Zeichnet einen gefüllten Kreis
        
        Args:
            x: X-Position des Mittelpunkts
            y: Y-Position des Mittelpunkts
            r: Radius
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        # Bresenham-Kreis-Algorithmus mit horizontalen Linien füllen
        x_pos = 0
        y_pos = r
        d = 3 - 2 * r
        
        # Mittellinie
        self.display.hline(x - r, y, 2 * r + 1, color)
        
        while y_pos >= x_pos:
            x_pos += 1
            if d > 0:
                y_pos -= 1
                d = d + 4 * (x_pos - y_pos) + 10
            else:
                d = d + 4 * x_pos + 6
            
            # Zeichne horizontale Linien für alle 8 Symmetrie-Positionen
            self.display.hline(x - x_pos, y + y_pos, 2 * x_pos + 1, color)
            self.display.hline(x - x_pos, y - y_pos, 2 * x_pos + 1, color)
            self.display.hline(x - y_pos, y + x_pos, 2 * y_pos + 1, color)
            self.display.hline(x - y_pos, y - x_pos, 2 * y_pos + 1, color)
    
    def _draw_circle_points(self, xc, yc, x, y, color):
        """Hilfsfunktion zum Zeichnen der 8 Kreispunkte"""
        points = [
            (xc + x, yc + y), (xc - x, yc + y),
            (xc + x, yc - y), (xc - x, yc - y),
            (xc + y, yc + x), (xc - y, yc + x),
            (xc + y, yc - x), (xc - y, yc - x)
        ]
        for px, py in points:
            if 0 <= px < self.width and 0 <= py < self.height:
                self.display.pixel(px, py, color)
    
    def line(self, x1, y1, x2, y2, color=1):
        """
        Zeichnet eine Linie
        
        Args:
            x1: X-Position des Startpunkts
            y1: Y-Position des Startpunkts
            x2: X-Position des Endpunkts
            y2: Y-Position des Endpunkts
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        self.display.line(x1, y1, x2, y2, color)
    
    def hline(self, x, y, w, color=1):
        """
        Zeichnet eine horizontale Linie
        
        Args:
            x: X-Position des Startpunkts
            y: Y-Position (verläuft horizontal)
            w: Breite/Länge der Linie
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        self.display.hline(x, y, w, color)
    
    def vline(self, x, y, h, color=1):
        """
        Zeichnet eine vertikale Linie
        
        Args:
            x: X-Position (verläuft vertikal)
            y: Y-Position des Startpunkts
            h: Höhe/Länge der Linie
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        """
        if not self.enabled:
            return
        
        self.display.vline(x, y, h, color)
    
    def clear(self):
        """Löscht den Puffer (Framebuffer). Mit show() auf das Display übertragen."""
        if not self.enabled:
            return
        
        self.display.fill(0)
    
    def show(self):
        """Aktualisiert das Display (für manuelle Buffer-Verwaltung)"""
        if not self.enabled:
            return
        
        self.display.show()
    
    def map(self, value, in_min, in_max, out_min, out_max):
        """
        Bildet einen Wert aus einem Eingabebereich auf einen Ausgabebereich ab.
        Nützlich für Sensordaten (z.B. 10-Bit ADC auf Pixel-Breite abbilden)
        
        Args:
            value: Der abzubildende Wert
            in_min: Minimaler Eingabewert
            in_max: Maximaler Eingabewert
            out_min: Minimaler Ausgabewert
            out_max: Maximaler Ausgabewert
        
        Returns:
            Die abgebildete Ganzzahl
        
        Beispiel:
            # 10-Bit ADC (0-1023) auf Display-Breite (0-128) abbilden
            pixel_x = oled.map(adc_value, 0, 1023, 0, 128)
        """
        # Constraint Eingabewert
        if value < in_min:
            value = in_min
        if value > in_max:
            value = in_max
        
        # Lineare Abbildung
        return int((value - in_min) * (out_max - out_min) / (in_max - in_min) + out_min)
    
    def progress_bar(self, x, y, width, height, percent, color=1):
        """
        Zeichnet einen Fortschrittsbalken (z.B. für Batteriestand oder Download-Progress)
        
        Args:
            x: X-Position der oberen linken Ecke
            y: Y-Position der oberen linken Ecke
            width: Breite des Balkens
            height: Höhe des Balkens
            percent: Prozentwert (0-100)
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        
        Beispiel:
            oled.progress_bar(10, 30, 108, 10, 75)  # 75% gefüllt
            oled.show()  # Anzeigen
        """
        if not self.enabled:
            return
        
        # Constraint Prozentwert
        if percent < 0:
            percent = 0
        if percent > 100:
            percent = 100
        
        # Äußerer Rahmen
        self.display.rect(x, y, width, height, color)
        
        # Gefüllter innerer Bereich
        fill_width = int((percent / 100.0) * (width - 2))
        self.display.fill_rect(x + 1, y + 1, fill_width, height - 2, color)
    
    def draw_bar(self, x, y, width, height, value_percent, color=1):
        """
        Zeichnet einen Balken basierend auf einem Prozentwert.
        Kann horizontal oder vertikal ausgerichtet sein (abhängig von width/height Verhältnis).
        
        Args:
            x: X-Position der oberen linken Ecke
            y: Y-Position der oberen linken Ecke
            width: Breite des Balkens
            height: Höhe des Balkens
            value_percent: Der Wert als Prozentsatz (0-100)
            color: 1 für an, 0 für aus (Standard: 1)
        
        Hinweis: Rufen Sie show() auf, um die Änderungen anzuzeigen
        
        Beispiel:
            # Vertikale Balken-Anzeige (Audio-Visualizer)
            oled.draw_bar(10, 10, 8, 50, 60)   # 60% gefüllt
            oled.draw_bar(25, 10, 8, 50, 80)   # 80% gefüllt
            oled.show()  # Alle Balken auf einmal anzeigen
            
            # Horizontale Balken-Anzeige
            oled.draw_bar(10, 30, 100, 10, 40)  # 40% gefüllt
            oled.show()  # Anzeigen
        """
        if not self.enabled:
            return
        
        # Constraint Prozentwert
        if value_percent < 0:
            value_percent = 0
        if value_percent > 100:
            value_percent = 100
        
        # Vertikale Ausrichtung (height > width)
        if height > width:
            fill_height = int((value_percent / 100.0) * height)
            # Balken von unten nach oben füllen
            self.display.fill_rect(x, y + height - fill_height, width, fill_height, color)
        else:
            # Horizontale Ausrichtung (width >= height)
            fill_width = int((value_percent / 100.0) * width)
            self.display.fill_rect(x, y, fill_width, height, color)

    def boxplot(self, x, y, b, h, werte, von, bis, details=False, nachkomma=1, color=1):
        """
        Zeichnet einen waagrechten Boxplot einer Messreihe.

        Ein Boxplot fasst eine Messreihe mit fuenf Kennwerten zusammen:

            Minimum |-----[ Q1 | Median | Q3 ]-----| Maximum

        - Die Box reicht vom unteren Quartil Q1 bis zum oberen Quartil Q3.
          In ihr liegt die mittlere Haelfte aller Messwerte.
        - Der Strich in der Box ist der Median: Die Haelfte der Werte liegt
          darunter, die andere Haelfte darueber.
        - Die Antennen (Whisker) reichen bis zum kleinsten und groessten Wert.

        Q1 und Q3 sind die Mediane der unteren und der oberen Haelfte der
        sortierten Werte (bei ungerader Anzahl ohne den Median selbst).

        Args:
            x: X-Position der oberen linken Ecke
            y: Y-Position der oberen linken Ecke
            b: Breite in Pixeln
            h: Hoehe in Pixeln
            werte: Liste der Messwerte (mindestens ein Wert)
            von: Skalenanfang (Wert am linken Rand)
            bis: Skalenende (Wert am rechten Rand)
            details: False = nur der Boxplot, platzsparend (Standard)
                     True = zusaetzlich Skala, Median, Quartile, Minimum,
                     Maximum und Anzahl als Text (braucht h >= 40, am besten b = 128)
            nachkomma: Nachkommastellen der Kennwerte bei details=True (Standard: 1)
            color: 1 fuer an, 0 fuer aus (Standard: 1)

        Returns:
            Dictionary mit den Kennwerten 'n', 'min', 'q1', 'median', 'q3', 'max'

        Hinweis: Rufen Sie show() auf, um die Aenderungen anzuzeigen.
        Werte ausserhalb von von..bis werden am Rand der Skala gezeichnet.

        Beispiel:
            messwerte = [21.3, 22.0, 22.4, 23.1, 22.8, 21.9, 24.5]
            oled.clear()
            oled.boxplot(0, 20, 128, 20, messwerte, 20, 26)   # Skala von 20 bis 26 Grad C
            oled.show()
        """
        kennwerte = self._boxplot_kennwerte(werte)
        if bis <= von:
            raise ValueError("boxplot: bis muss groesser als von sein")
        if details and h < 40:
            raise ValueError("boxplot: details=True braucht mindestens h=40 Pixel")
        if not self.enabled:
            return kennwerte

        # Bei details=True stehen unter dem Boxplot 4 Textzeilen mit je 8 Pixeln
        hoehe_box = h - 32 if details else h

        def pixel_x(wert):
            """Rechnet einen Messwert in eine X-Position auf der Skala um."""
            if wert < von:
                wert = von
            if wert > bis:
                wert = bis
            return x + int((wert - von) * (b - 1) / (bis - von) + 0.5)

        x_min = pixel_x(kennwerte['min'])
        x_q1 = pixel_x(kennwerte['q1'])
        x_median = pixel_x(kennwerte['median'])
        x_q3 = pixel_x(kennwerte['q3'])
        x_max = pixel_x(kennwerte['max'])
        y_mitte = y + hoehe_box // 2
        rand = hoehe_box // 4

        # Antennen (Whisker) mit Endstrichen bei Minimum und Maximum
        self.display.hline(x_min, y_mitte, x_q1 - x_min, color)
        self.display.hline(x_q3 + 1, y_mitte, x_max - x_q3, color)
        self.display.vline(x_min, y + rand, hoehe_box - 2 * rand, color)
        self.display.vline(x_max, y + rand, hoehe_box - 2 * rand, color)

        # Box von Q1 bis Q3 und Median-Strich
        self.display.rect(x_q1, y, x_q3 - x_q1 + 1, hoehe_box, color)
        self.display.vline(x_median, y, hoehe_box, color)

        if details:
            format_kennwert = '%.' + str(int(nachkomma)) + 'f'
            spalte_2 = x + b // 2
            zeile = y + hoehe_box + 1

            # Skala: Anfang links, Ende rechtsbuendig
            text_von = self._zahl_als_text(von, format_kennwert)
            text_bis = self._zahl_als_text(bis, format_kennwert)
            breite_bis = len(text_bis) * (FONT_SANS_WIDTH + 1) - 1
            self._sans_text(text_von, x, zeile, color)
            self._sans_text(text_bis, x + b - breite_bis, zeile, color)

            # Kennwerte in zwei Spalten
            zeilen = (
                ('Med ' + format_kennwert % kennwerte['median'], 'n ' + str(kennwerte['n'])),
                ('Q1 ' + format_kennwert % kennwerte['q1'], 'Q3 ' + format_kennwert % kennwerte['q3']),
                ('Min ' + format_kennwert % kennwerte['min'], 'Max ' + format_kennwert % kennwerte['max']),
            )
            for links, rechts in zeilen:
                zeile += FONT_SANS_HEIGHT + 1
                self._sans_text(links, x, zeile, color)
                self._sans_text(rechts, spalte_2, zeile, color)

        return kennwerte

    @staticmethod
    def _median(sortiert):
        """Median einer bereits sortierten Liste."""
        mitte = len(sortiert) // 2
        if len(sortiert) % 2:
            return sortiert[mitte]
        return (sortiert[mitte - 1] + sortiert[mitte]) / 2

    def _boxplot_kennwerte(self, werte):
        """Berechnet Anzahl, Minimum, Quartile, Median und Maximum."""
        sortiert = sorted(werte)
        n = len(sortiert)
        if n == 0:
            raise ValueError("boxplot: werte ist leer, mindestens ein Messwert noetig")

        haelfte = n // 2
        if n == 1:
            q1 = q3 = sortiert[0]
        else:
            q1 = self._median(sortiert[:haelfte])        # untere Haelfte
            q3 = self._median(sortiert[n - haelfte:])    # obere Haelfte

        return {
            'n': n,
            'min': sortiert[0],
            'q1': q1,
            'median': self._median(sortiert),
            'q3': q3,
            'max': sortiert[-1],
        }

    @staticmethod
    def _zahl_als_text(wert, format_kennwert):
        """Ganze Zahlen ohne Nachkommastellen, sonst mit format_kennwert."""
        if isinstance(wert, int):
            return str(wert)
        return format_kennwert % wert

    def _sans_text(self, text, x, y, color):
        """Schreibt Text mit der kleinen Sans-Font (5x7) in den Puffer."""
        self._draw_text_with_font(text, x, y, FONT_SANS, FONT_SANS_WIDTH,
                                  FONT_SANS_HEIGHT, scale=1, color=color)

    # ------------------------------------------------------------------
    # Bilder / SVG
    # ------------------------------------------------------------------

    def show_image(self, data, x=0, y=0, width=None, height=None):
        """
        Zeigt ein 1-Bit-Bitmap (MONO_VLSB) an der Position (x, y) sofort an.

        Dies ist der robuste Weg, um beliebige Grafiken - auch aus SVG-Dateien -
        darzustellen: Die SVG wird vorab auf dem PC mit dem Hilfsskript
        'svg_zu_bitmap.py' in ein MONO_VLSB-Bytearray (gleiches Format wie
        LOGO_PBM) gewandelt und hier nur noch angezeigt.

        'data' darf bequem auf mehrere Arten uebergeben werden:
            - Modulname als String:  'bild1_bitmap'   (wird automatisch
              importiert; WIDTH/HEIGHT werden daraus gelesen)
            - das importierte Modul selbst (mit BITMAP/WIDTH/HEIGHT)
            - rohe bytes/bytearray im MONO_VLSB-Format

        So entfaellt das manuelle 'from bild1_bitmap import BITMAP, WIDTH, HEIGHT'.

        Args:
            data: Modulname (str), Modul oder bytes/bytearray (MONO_VLSB)
            x: X-Position der oberen linken Ecke (Standard: 0)
            y: Y-Position der oberen linken Ecke (Standard: 0)
            width: Bildbreite in Pixeln (Standard: aus Modul bzw. Displaybreite)
            height: Bildhoehe in Pixeln (Standard: aus Modul bzw. Displayhoehe)

        Hinweis: Uebertraegt den ganzen Puffer direkt auf das Display, show() ist
        nicht noetig. Fuer mehrere Bilder, Bild mit Text oder Spiele draw_image()
        verwenden und am Ende einmal show() aufrufen.

        Beispiel:
            oled.show_image('bild1_bitmap')   # Modulname genuegt
        """
        if not self.enabled:
            return

        self.draw_image(data, x, y, width, height)
        self.display.show()

    def draw_image(self, data, x=0, y=0, width=None, height=None):
        """
        Zeichnet ein 1-Bit-Bitmap nur in den Puffer.

        Gleiche Argumente wie show_image(). Gedacht fuer mehrere Bilder
        uebereinander, Bild mit Text und Spielfiguren.

        Hinweis: Rufen Sie show() auf, um die Aenderungen anzuzeigen

        Beispiel:
            oled.clear()
            oled.draw_image('karte_bitmap')
            oled.draw_image('figur_bitmap', 20, 8)
            oled.show()
        """
        if not self.enabled:
            return

        data, mw, mh = self._bild_aufloesen(data)
        if width is None:
            width = mw
        if height is None:
            height = mh

        # FrameBuffer benoetigt ein bytearray (mutable)
        buf = data if isinstance(data, bytearray) else bytearray(data)
        fb = framebuf.FrameBuffer(buf, width, height, framebuf.MONO_VLSB)
        self.display.blit(fb, x, y)

    def _bild_aufloesen(self, quelle):
        """Ermittelt (daten, breite, hoehe) aus Modulname, Modul oder bytes."""
        # Modulname als String -> Modul importieren
        if isinstance(quelle, str):
            quelle = __import__(quelle)
        # Modul/Objekt mit BITMAP (vom Konverter erzeugt)
        if hasattr(quelle, 'BITMAP'):
            return (quelle.BITMAP,
                    getattr(quelle, 'WIDTH', self.width),
                    getattr(quelle, 'HEIGHT', self.height))
        # rohe bytes/bytearray
        return quelle, self.width, self.height

    def slideshow(self, bilder, pause=2.0, loop=False, clear=True, x=0, y=0):
        """
        Zeigt mehrere Bilder nacheinander als Diashow.

        Erspart das wiederholte Importieren und show_image()/show() je Bild.

        Args:
            bilder: Liste von Bildern - je Eintrag Modulname (str), Modul
                    oder bytes/bytearray (MONO_VLSB)
            pause: Anzeigedauer pro Bild in Sekunden (Standard: 2.0)
            loop: True = endlos wiederholen (mit Strg-C / Reset beenden)
            clear: True = vor jedem Bild den Puffer loeschen (Standard: True)
            x, y: Position der Bilder (Standard: 0, 0)

        Beispiel:
            oled.slideshow(['bild1_bitmap', 'bild2_bitmap', 'bild3_bitmap'],
                           pause=1.5, loop=True)
        """
        if not self.enabled:
            return

        while True:
            for bild in bilder:
                if clear:
                    self.display.fill(0)
                self.draw_image(bild, x, y)
                self.display.show()
                time.sleep(pause)
            if not loop:
                break

    def show_svg(self, datei, x=0, y=0, scale=1.0, color=1, clear=True):
        """
        Laedt eine SVG-Datei vom ESP32 und zeichnet sie direkt.

        Bequemer Weg fuer einfache SVGs: Datei aufs Board kopieren, dann
        show_svg('icon.svg') aufrufen – ohne PC-Konverter. Unterstuetzt die
        gleiche SVG-Teilmenge wie draw_svg() (line/rect/circle/polyline/polygon/
        path mit M/L/H/V/Z; keine Ellipsen/Fuellungen/Transformationen).

        Fuer komplexe Grafiken mit allen SVG-Features stattdessen den PC-
        Konverter svg_zu_bitmap.py verwenden -> show_image('..._bitmap').

        Args:
            datei: Pfad zur SVG-Datei auf dem ESP32 (z.B. 'icon.svg')
            x, y: Position (Standard: 0, 0)
            scale: Skalierungsfaktor (Standard: 1.0)
            color: 1 fuer an, 0 fuer aus (Standard: 1)
            clear: True = Puffer vorher loeschen (Standard: True)

        Hinweis: Uebertraegt das Bild direkt auf das Display, show() ist nicht noetig.

        Beispiel:
            oled.show_svg('smiley.svg')
        """
        if not self.enabled:
            return
        if clear:
            self.display.fill(0)
        with open(datei, 'r') as f:
            svg = f.read()
        self.draw_svg(svg, x, y, scale, color)
        self.display.show()

    def show_bmp(self, datei, x=0, y=0, clear=True):
        """
        Laedt eine BMP-Datei vom ESP32 und zeigt sie an.

        Bequemer Weg fuer Fotos/Grafiken: BMP-Datei aufs Board kopieren, dann
        show_bmp('foto.bmp') aufrufen – ohne PC-Konverter. Unterstuetzt
        monochromes (1-Bit) BMP und wandelt Farbbilder automatisch in
        Schwarz/Weiss um (Schwellwert 128).

        Fuer andere Formate (PNG/JPG) zuerst auf dem PC in BMP umwandeln oder
        den PC-Konverter svg_zu_bitmap.py nutzen.

        Args:
            datei: Pfad zur BMP-Datei auf dem ESP32 (z.B. 'foto.bmp')
            x, y: Position der oberen linken Ecke (Standard: 0, 0)
            clear: True = Puffer vorher loeschen (Standard: True)

        Hinweis: Uebertraegt das Bild direkt auf das Display, show() ist nicht noetig.

        Beispiel:
            oled.show_bmp('logo.bmp')
        """
        if not self.enabled:
            return
        if clear:
            self.display.fill(0)
        data, w, h = self._bmp_laden(datei)
        self.show_image(data, x, y, w, h)

    def _bmp_laden(self, datei):
        """Liest eine BMP-Datei und gibt (MONO_VLSB-bytes, breite, hoehe) zurueck."""
        with open(datei, 'rb') as f:
            # BMP-Header pruefen (14 Bytes)
            if f.read(2) != b'BM':
                raise ValueError("Keine gueltige BMP-Datei (fehlt 'BM'-Signatur)")
            f.read(8)  # Dateigroesse + reserviert ueberspringen
            pixel_offset = int.from_bytes(f.read(4), 'little')

            # DIB-Header (min. 40 Bytes)
            dib_size = int.from_bytes(f.read(4), 'little')
            w = int.from_bytes(f.read(4), 'little')
            h = int.from_bytes(f.read(4), 'little')
            f.read(2)  # Planes
            bpp = int.from_bytes(f.read(2), 'little')

            # Zur Pixeldaten-Position springen
            f.seek(pixel_offset)

            # Pixeldaten lesen und in MONO_VLSB umwandeln
            pages = (h + 7) // 8
            buf = bytearray(pages * w)

            # BMP speichert Zeilen von unten nach oben, jede Zeile auf 4-Byte-Grenze gepaddet
            row_bytes = (w * bpp + 7) // 8
            padding = (4 - (row_bytes % 4)) % 4

            for row in range(h):
                y = h - 1 - row  # BMP von unten nach oben
                row_data = f.read(row_bytes)
                f.read(padding)

                for x in range(w):
                    # Pixel extrahieren (1-Bit: direkt, 24/32-Bit: Schwellwert)
                    if bpp == 1:
                        byte_idx = x // 8
                        bit_idx = 7 - (x % 8)
                        pixel = (row_data[byte_idx] >> bit_idx) & 1
                    elif bpp == 24:
                        idx = x * 3
                        r, g, b = row_data[idx:idx+3]
                        gray = (r + g + b) // 3
                        pixel = 1 if gray < 128 else 0  # dunkel = an
                    elif bpp == 32:
                        idx = x * 4
                        r, g, b = row_data[idx:idx+3]
                        gray = (r + g + b) // 3
                        pixel = 1 if gray < 128 else 0
                    else:
                        raise ValueError("Nicht unterstuetztes BMP-Format (bpp=%d)" % bpp)

                    # In MONO_VLSB-Buffer schreiben
                    page = y // 8
                    bit = y % 8
                    if pixel:
                        buf[page * w + x] |= (1 << bit)

            return bytes(buf), w, h

    def draw_svg(self, svg, x=0, y=0, scale=1.0, color=1):
        """
        Zeichnet eine VEREINFACHTE SVG direkt auf dem ESP32.

        Unterstuetzt wird nur eine Teilmenge von SVG (kein voller Renderer!):
            <line>, <rect>, <circle>, <polyline>, <polygon>
            <path> mit den Kommandos M/L/H/V/Z (absolut + relativ)

        Bewusst NICHT unterstuetzt (Speicher/Rechenleistung):
            - Kurven (C/S/Q/T/A) werden als Gerade zum Endpunkt angenaehert
            - Transformationen, Stile/CSS, Farbverlaeufe, Fuellungen, Text
        Fuer komplexe Grafiken stattdessen show_image() verwenden.

        Args:
            svg: SVG als String (Inhalt der Datei)
            x: X-Offset, auf den die SVG-Koordinaten verschoben werden
            y: Y-Offset
            scale: Skalierungsfaktor fuer alle Koordinaten (Standard: 1.0)
            color: 1 fuer an, 0 fuer aus (Standard: 1)

        Hinweis: Rufen Sie show() auf, um die Aenderungen anzuzeigen

        Beispiel:
            svg = open('icon.svg').read()
            oled.draw_svg(svg, 0, 0, scale=1.0)
            oled.show()
        """
        if not self.enabled:
            return

        i = 0
        n = len(svg)
        while True:
            lt = svg.find('<', i)
            if lt == -1:
                break
            gt = svg.find('>', lt)
            if gt == -1:
                break
            tag = svg[lt + 1:gt]
            i = gt + 1

            # Schliessende Tags, Kommentare, Deklarationen ueberspringen
            if not tag or tag[0] in '/?!':
                continue

            # Elementname bestimmen
            sp = 0
            tlen = len(tag)
            while sp < tlen and tag[sp] not in ' \t\r\n/':
                sp += 1
            name = tag[:sp].lower()
            attrs = self._parse_svg_attrs(tag[sp:])

            if name == 'line':
                x1 = self._svg_f(attrs, 'x1')
                y1 = self._svg_f(attrs, 'y1')
                x2 = self._svg_f(attrs, 'x2')
                y2 = self._svg_f(attrs, 'y2')
                self.display.line(int(x + x1 * scale), int(y + y1 * scale),
                                  int(x + x2 * scale), int(y + y2 * scale), color)
            elif name == 'rect':
                rx = self._svg_f(attrs, 'x')
                ry = self._svg_f(attrs, 'y')
                w = self._svg_f(attrs, 'width')
                h = self._svg_f(attrs, 'height')
                self.display.rect(int(x + rx * scale), int(y + ry * scale),
                                  int(w * scale), int(h * scale), color)
            elif name == 'circle':
                cx = self._svg_f(attrs, 'cx')
                cy = self._svg_f(attrs, 'cy')
                r = self._svg_f(attrs, 'r')
                self.draw_circle(int(x + cx * scale), int(y + cy * scale),
                                 int(r * scale), color)
            elif name in ('polyline', 'polygon'):
                self._draw_svg_poly(attrs.get('points', ''), x, y, scale,
                                    color, close=(name == 'polygon'))
            elif name == 'path':
                self._draw_svg_path(attrs.get('d', ''), x, y, scale, color)

    def _parse_svg_attrs(self, s):
        """Extrahiert attr="wert"-Paare aus einem Tag (MicroPython-tauglich)."""
        attrs = {}
        i = 0
        n = len(s)
        while i < n:
            eq = s.find('=', i)
            if eq == -1:
                break
            # Attributname rueckwaerts ab '=' lesen
            j = eq - 1
            while j >= 0 and s[j] in ' \t\r\n':
                j -= 1
            k = j
            while k >= 0 and s[k] not in ' \t\r\n':
                k -= 1
            name = s[k + 1:j + 1].lower()
            # Wert lesen (in Anfuehrungszeichen oder bis Whitespace)
            v = eq + 1
            while v < n and s[v] in ' \t\r\n':
                v += 1
            if v < n and s[v] in '"\'':
                q = s[v]
                end = s.find(q, v + 1)
                if end == -1:
                    break
                attrs[name] = s[v + 1:end]
                i = end + 1
            else:
                end = v
                while end < n and s[end] not in ' \t\r\n':
                    end += 1
                attrs[name] = s[v:end]
                i = end
        return attrs

    def _svg_f(self, attrs, key, default=0.0):
        """Liest einen Attributwert als float (robust gegen Einheiten wie 'px')."""
        val = attrs.get(key)
        if val is None:
            return default
        num = ''
        for ch in val:
            if ch in '0123456789.+-eE':
                num += ch
            else:
                break
        try:
            return float(num)
        except ValueError:
            return default

    def _draw_svg_poly(self, points, ox, oy, scale, color, close=False):
        """Zeichnet polyline/polygon aus 'x,y x,y ...'."""
        coords = []
        for tok in points.replace(',', ' ').split():
            try:
                coords.append(float(tok))
            except ValueError:
                pass
        pts = []
        for p in range(0, len(coords) - 1, 2):
            pts.append((int(ox + coords[p] * scale), int(oy + coords[p + 1] * scale)))
        for p in range(len(pts) - 1):
            self.display.line(pts[p][0], pts[p][1], pts[p + 1][0], pts[p + 1][1], color)
        if close and len(pts) > 1:
            self.display.line(pts[-1][0], pts[-1][1], pts[0][0], pts[0][1], color)

    def _tokenize_svg_path(self, d):
        """Zerlegt das d-Attribut in Kommando- und Zahl-Tokens."""
        tokens = []
        num = ''
        for ch in d:
            if ch in 'MmLlHhVvZzCcSsQqTtAa':
                if num:
                    tokens.append(num)
                    num = ''
                tokens.append(ch)
            elif ch in ' \t\r\n,':
                if num:
                    tokens.append(num)
                    num = ''
            elif ch == '-':
                if num and num[-1] not in 'eE':
                    tokens.append(num)
                    num = '-'
                else:
                    num += ch
            else:
                num += ch
        if num:
            tokens.append(num)
        return tokens

    def _draw_svg_path(self, d, ox, oy, scale, color):
        """Zeichnet <path> (M/L/H/V/Z; Kurven als Gerade zum Endpunkt)."""
        tokens = self._tokenize_svg_path(d)
        n = len(tokens)
        i = 0
        cx = cy = 0.0   # aktuelle Position
        sx = sy = 0.0   # Startpunkt des Teilpfads
        cmd = None

        def draw_to(nx, ny):
            self.display.line(int(ox + cx * scale), int(oy + cy * scale),
                              int(ox + nx * scale), int(oy + ny * scale), color)

        while i < n:
            tok = tokens[i]
            if len(tok) == 1 and tok in 'MmLlHhVvZzCcSsQqTtAa':
                cmd = tok
                i += 1
                if cmd in 'Zz':
                    draw_to(sx, sy)
                    cx, cy = sx, sy
                continue
            if cmd is None:
                i += 1
                continue

            rel = cmd.islower()
            c = cmd.upper()
            try:
                if c == 'M':
                    nx = float(tokens[i]); ny = float(tokens[i + 1]); i += 2
                    if rel:
                        nx += cx; ny += cy
                    cx, cy = nx, ny
                    sx, sy = nx, ny
                    cmd = 'l' if rel else 'L'   # Folgepaare sind Linien
                elif c == 'L':
                    nx = float(tokens[i]); ny = float(tokens[i + 1]); i += 2
                    if rel:
                        nx += cx; ny += cy
                    draw_to(nx, ny); cx, cy = nx, ny
                elif c == 'H':
                    nx = float(tokens[i]); i += 1
                    if rel:
                        nx += cx
                    draw_to(nx, cy); cx = nx
                elif c == 'V':
                    ny = float(tokens[i]); i += 1
                    if rel:
                        ny += cy
                    draw_to(cx, ny); cy = ny
                elif c == 'C':           # cubic: Endpunkt = letztes Paar
                    nx = float(tokens[i + 4]); ny = float(tokens[i + 5]); i += 6
                    if rel:
                        nx += cx; ny += cy
                    draw_to(nx, ny); cx, cy = nx, ny
                elif c in ('S', 'Q'):    # 4 Zahlen, Endpunkt = letztes Paar
                    nx = float(tokens[i + 2]); ny = float(tokens[i + 3]); i += 4
                    if rel:
                        nx += cx; ny += cy
                    draw_to(nx, ny); cx, cy = nx, ny
                elif c == 'T':
                    nx = float(tokens[i]); ny = float(tokens[i + 1]); i += 2
                    if rel:
                        nx += cx; ny += cy
                    draw_to(nx, ny); cx, cy = nx, ny
                elif c == 'A':           # arc: Endpunkt = letztes Paar
                    nx = float(tokens[i + 5]); ny = float(tokens[i + 6]); i += 7
                    if rel:
                        nx += cx; ny += cy
                    draw_to(nx, ny); cx, cy = nx, ny
                else:
                    i += 1
            except (IndexError, ValueError):
                break


# Beispiel-Verwendung:
# from machine import I2C, Pin
# i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
# oled = OLED(i2c, chip='ssd1306', enabled=True)
# 
# # Alle Zeichenbefehle schreiben in den Puffer
# oled.print("Hello World", 0, 0)  # mit Systemschriftart (Serif-Standard)
# oled.print("Hello World", 0, 10, font='sans')  # serifenlose Schrift
# oled.print("Hello World", 0, 20, font='sans', scale=2)  # größer
# oled.show()  # JETZT erst anzeigen - verhindert Flimmern!
# 
# # Grafik-Beispiel
# oled.clear()
# oled.draw_rect(10, 10, 50, 30)  # Rechteck-Umriss
# oled.fill_rect(70, 10, 50, 30)  # gefülltes Rechteck
# oled.draw_circle(40, 40, 15)  # Kreis-Umriss
# oled.fill_circle(90, 40, 15)  # gefüllter Kreis
# oled.line(0, 0, 127, 63)
# oled.show()  # Alles auf einmal anzeigen
#
# Für SH1106 Display:
# oled = OLED(i2c, chip='sh1106', enabled=True)
