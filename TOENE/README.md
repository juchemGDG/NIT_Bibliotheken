# NIT Bibliothek: TOENE

## Beschreibung

Diese Bibliothek spielt Melodien anhand von Notenlisten mit deutscher Notennotation.
Jeder Eintrag hat das Format `(notenname, daueranteil)` und kann direkt abgespielt werden.
TOENE eignet sich fuer bekannte Songs, da Noten wie `C4`, `F#4` oder `H4` leicht lesbar sind.
Fuer Notenlisten aus englischen Quellen laesst sich auf englische Notation umschalten.
Die Geschwindigkeit wird in Viertelnoten pro Minute (BPM) eingestellt und kann jederzeit angepasst werden.

## Features

- Notenwiedergabe mit String-Notation (`C4`, `G#4`, `H4`, `P`)
- Deutsche Notation als Standard (`H`, `B` = `A#`), englische Notation umschaltbar
- Vollstaendige Frequenz-Tabelle von C1 bis H7
- Pausen mit `P` als Notenname
- Liedwiedergabe aus Listen (`spiele_lied`)
- Tempo-Steuerung per BPM (`bpm`-Konstruktoralias, `set_geschwindigkeit`/`get_geschwindigkeit`, Aliase `set_bpm`/`get_bpm`)
- Stop-Funktion zum sofortigen Stummschalten (`stop`)
- Kompatibilitaetsmethoden (`tone`, `noTone`)
- Kompatibilitaetsklasse `Music` fuer bestehende Altprojekte (alte Notenlisten mit `B` = 494 Hz: `notation="englisch"`)
- Funktioniert mit passivem Lautsprecher am PWM-Pin

## Hardware

Unterstuetzte Hardware:
- ESP32 mit MicroPython
- Passiver Piezo-Lautsprecher oder kleiner Summer
- PWM-faehiger GPIO-Pin

Technische Hinweise:
- Note `P` steht fuer Pause.
- Dauerwerte sind Anteile einer ganzen Note, z. B. `1/4` fuer eine Viertelnote.
- Bei 60 BPM dauert eine Viertelnote eine Sekunde, bei 120 BPM eine halbe Sekunde.
- Eine Trennpause von bis zu 10 ms ist in der Dauer jedes Tons enthalten;
  bei sehr kurzen Toenen betraegt sie hoechstens die halbe Notendauer.
- Gegenueber der frueheren Berechnung klingen bestehende Notenlisten bei
  unveraenderter BPM-Einstellung etwa viermal langsamer.

Deutsche und englische Notennamen unterscheiden sich nur bei H und B:

| Ton | Frequenz (4. Oktave) | `notation="deutsch"` (Standard) | `notation="englisch"` |
|---|---|---|---|
| H / englisch B | 494 Hz | `H4` | `B4` |
| B / englisch Bb (= A#) | 466 Hz | `B4` oder `A#4` | `A#4` |

Achtung: In der deutschen Notation ist `B4` der tiefere Ton (466 Hz).
Notenlisten aus englischen Quellen deshalb mit `notation="englisch"` abspielen.

## Anschluss

```text
Lautsprecher +  -----> GPIO 15 (PWM)
Lautsprecher -  -----> GND
```

Die Pinwahl ist frei, solange der GPIO PWM unterstuetzt.

## Installation

Datei `nitbw_toene.py` auf den ESP32 kopieren (z. B. nach `/lib`).

Import:

```python
from nitbw_toene import TOENE
```

## Schnellstart

```python
from machine import Pin
from nitbw_toene import TOENE

speaker = TOENE(Pin(15), geschwindigkeit=60)

lied = [
    ("C4", 1 / 4), ("D4", 1 / 4), ("E4", 1 / 4),
    ("P", 1 / 4),
    ("G4", 1 / 2),
]

speaker.spiele_lied(lied)
speaker.stop()
```

## API-Referenz

### Konstruktor

```python
TOENE(pin, geschwindigkeit=60, notation="deutsch", bpm=None)
```

| Parameter | Typ | Standard | Beschreibung |
|---|---|---|---|
| `pin` | Pin | - | PWM-Pinobjekt, z. B. `Pin(15)` |
| `geschwindigkeit` | int | 60 | Tempo in Viertelnoten pro Minute (BPM), gueltig 20-300 |
| `notation` | str | `"deutsch"` | `"deutsch"` (`H4` = 494 Hz, `B4` = 466 Hz) oder `"englisch"` (`B4` = 494 Hz) |
| `bpm` | int oder None | `None` | Alias fuer `geschwindigkeit`; hat Vorrang, wenn beide angegeben sind |

Beide Tempo-Schreibweisen sind gueltig, zum Beispiel
`TOENE(Pin(15), bpm=120)`. Der bestehende Parameter `geschwindigkeit` bleibt
aus Kompatibilitaetsgruenden erhalten. Werte ausserhalb von 20-300 BPM setzen
das Tempo auf 60 BPM, im Konstruktor genauso wie bei `set_geschwindigkeit`.

Ohne Angabe von `notation` gilt immer die deutsche Notation, auch bei der
Kompatibilitaetsklasse `Music`. Alte Notenlisten mit `B` fuer den Ton H mit
`notation="englisch"` abspielen.

### Methodenuebersicht

| Methode | Rueckgabe | Beschreibung |
|---|---|---|
| `ton(note)` | - | Spielt ein Tupel `(notenname, daueranteil)` |
| `spiele_lied(lied)` | - | Spielt eine komplette Notenliste |
| `set_geschwindigkeit(bpm)` | - | Setzt das Tempo in BPM (20-300, sonst 60) |
| `set_bpm(bpm)` | - | Kurzname fuer `set_geschwindigkeit(bpm)` |
| `get_geschwindigkeit()` | int | Gibt das aktuelle BPM zurueck |
| `get_bpm()` | int | Kurzname fuer `get_geschwindigkeit()` |
| `stop()` | - | Schaltet den Lautsprecher stumm |
| `tone(note)` | - | Alias zu `ton` (Kompatibilitaet) |
| `noTone()` | - | Alias zu `stop` (Kompatibilitaet) |

## Beispiele

- `beispiel_toene.py`: Einzelnoten und kurzes Lied
- `beispiel_toene_lied.py`: Komplettes Lied (Alle meine Entchen)

Beispiel 1 - Einzelton:

```python
from machine import Pin
from nitbw_toene import TOENE

speaker = TOENE(Pin(15), geschwindigkeit=80)
speaker.ton(("A4", 1 / 4))
```

Beispiel 2 - Pause in der Melodie:

```python
lied = [("C4", 1 / 4), ("P", 1 / 4), ("C4", 1 / 4)]
speaker.spiele_lied(lied)
```

Beispiel 3 - Notenliste aus einer englischen Quelle:

```python
from machine import Pin
from nitbw_toene import TOENE

speaker = TOENE(Pin(15), geschwindigkeit=80, notation="englisch")
speaker.spiele_lied([("G4", 1 / 4), ("A4", 1 / 4), ("B4", 1 / 2)])  # B4 = 494 Hz
```

Beispiel 4 - Altcode mit Music-Klasse:

```python
from machine import Pin
from nitbw_toene import Music

alt = Music(Pin(15), 60)
alt.tone(("C4", 1 / 4))
alt.noTone()
```

## Lizenz

MIT-Lizenz, siehe zentrale Datei LICENSE im Repository-Root.
