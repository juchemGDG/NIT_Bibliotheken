# NIT Bibliothek: MLEARN_IPAD

## Beschreibung
`nitbw_mlearn_ipad.py` ist die schlanke Fassung von `nitbw_mlearn.py` fuer ESP32,
die vom iPad per Bluetooth programmiert werden. Dort lassen sich Programme ueber
32 kB nicht verarbeiten. Die Methoden heissen wie im Original, meist muss nur die
Import-Zeile geaendert werden.

Das Zusatzmodul `nitbw_datensammler.py` nimmt Messdaten per Taster auf und speichert
sie als CSV-Datei. Es ist dieselbe Datei wie im Ordner `MLEARN`.

| | `nitbw_mlearn` | `nitbw_mlearn_ipad` |
|---|---|---|
| Dateigroesse | ca. 54 kB | ca. 13 kB |
| kNN, Decision Tree, Random Forest, neuronales Netz | ja | ja |
| Accuracy, Konfusionsmatrix, Speichern/Laden | ja | ja |
| Logistische Regression | ja | nein |
| `daten_info`, `erklaere_...`, `feature_wichtigkeit`, `vergleiche` | ja | nein |

## Features

Algorithmen:
- kNN mit Min/Max-Skalierung
- Decision Tree (Gini-Index, mehrere Klassen)
- Random Forest
- Neuronales Netz mit einer versteckten Schicht

Daten und Bewertung:
- Messdaten per Taster sammeln (`nitbw_datensammler.py`)
- CSV-Import oder direkte Eingabe vom Sensor
- Aufteilung in Trainings- und Testdaten
- Accuracy und Konfusionsmatrix
- Baumregeln als Text ausgeben

Speicher:
- Messwerte liegen platzsparend als `array` im RAM
- Modelle als JSON speichern und laden, austauschbar mit `nitbw_mlearn`

## Hardware
- ESP32 mit MicroPython
- Beliebiger Sensor, der eine Liste von Zahlen liefert, z. B. AS7262, TCS3200 oder GY-61

## Anschluss
Die Bibliothek selbst braucht keine Hardware. Fuer die Sensorbeispiele:

| Bauteil | ESP32 |
|---|---|
| AS7262 VCC / GND | 3V3 / GND |
| AS7262 SCL | GPIO 22 |
| AS7262 SDA | GPIO 21 |
| Taster gegen GND (nur Sammeln, Standard) | GPIO 12 und GND |
| Taster gegen 3,3 V (nur Sammeln, `taster_active_low=False`) | GPIO 4 und 3V3 |
| GY-61 VCC / GND | 3V3 / GND |
| GY-61 XOUT / YOUT / ZOUT | GPIO 34 / GPIO 35 / GPIO 32 |

Fuer den Taster gegen 3,3 V nicht GPIO 12 verwenden: GPIO 12 ist ein
Strapping-Pin. Liegt er beim Einschalten auf HIGH (Taster gedrueckt), startet
der ESP32 je nach Modul nicht.

## Installation
1. `nitbw_mlearn_ipad.py` auf den ESP32 kopieren.
2. Fuer das Grundbeispiel zusaetzlich `farben_ipad.csv` kopieren.
3. Fuer die Farbbeispiele mit Sensor zusaetzlich `AS7262/nitbw_as7262.py` kopieren.
4. Zum Sammeln eigener Daten zusaetzlich `nitbw_datensammler.py` kopieren.
5. Fuer das Gestenbeispiel zusaetzlich `GY61/nitbw_gy61.py` kopieren.

```python
from nitbw_mlearn_ipad import MLearn
from nitbw_datensammler import DatenSammler  # optional
```

## Schnellstart
```python
from nitbw_mlearn_ipad import MLearn

model = MLearn(k=3)
model.load_csv('farben_ipad.csv', target=6)
model.train_knn()
print(model.predict_knn([608, 385, 824, 728, 883, 358]))  # 1.0 = Weiss
```

## API-Referenz

### Konstruktor: `MLearn(k=3, lr=0.02, epochs=200)`

| Parameter | Standard | Beschreibung |
|---|---|---|
| `k` | `3` | Anzahl Nachbarn fuer kNN |
| `lr` | `0.02` | Lernrate fuer das neuronale Netz |
| `epochs` | `200` | Trainingsdurchlaeufe fuer das neuronale Netz |

### Methoden

| Methode | Beschreibung |
|---|---|
| `load_csv(filename, separator=',', target=0)` | CSV mit Kopfzeile laden, `target` ist die Spalte des Labels (ab 0) |
| `add_sample(features, label)` | Einzelnen Datenpunkt hinzufuegen |
| `clear_data()` | Alle Daten loeschen |
| `split_data(anteil_test=0.2, seed=42)` | Daten mischen, gibt `(train, test)` zurueck |
| `train_knn()` / `predict_knn(features)` | k naechste Nachbarn |
| `train_tree(max_depth=3)` / `predict_tree(features)` | Decision Tree |
| `print_tree(feature_namen=None)` | Regeln des Baums ausgeben |
| `train_forest(n_trees=3, max_depth=3, seed=42)` / `predict_forest(features)` | Random Forest |
| `train_netz(hidden=8, epochs=None, lr=None)` / `predict_netz(features)` | Neuronales Netz |
| `predict_netz_wahrscheinlichkeiten(features)` | Wahrscheinlichkeit je Klasse |
| `accuracy(test_data, predict_fn)` | Anteil richtiger Vorhersagen (0.0 bis 1.0) |
| `konfusionsmatrix(test_data, predict_fn)` | Verwechslungen als Tabelle ausgeben |
| `save_model(filename, model_type='tree')` | `'tree'`, `'forest'`, `'knn'` oder `'netz'` speichern |
| `load_model(filename)` | Modell laden, gibt den Typ zurueck |

### Datensammler: `DatenSammler(taster_pin, csv_datei='daten.csv', spaltennamen=None, separator=',', taster_active_low=True)`

| Parameter | Standard | Beschreibung |
|---|---|---|
| `taster_pin` | - | GPIO-Nummer des Tasters |
| `csv_datei` | `'daten.csv'` | Name der CSV-Datei |
| `spaltennamen` | `None` | Kopfzeile der CSV-Datei, fuer `load_csv` immer angeben |
| `separator` | `','` | Trennzeichen |
| `taster_active_low` | `True` | `True`: Taster gegen GND (interner Pull-up), `False`: Taster gegen 3,3 V (interner Pull-down) |

| Methode | Beschreibung |
|---|---|
| `sammle(mess_funktion, labels, messungen_pro_label=10)` | Alle Labels nacheinander per Taster aufnehmen, gemessen wird nach dem Loslassen |
| `sammle_einzeln(mess_funktion, label)` | Sofort einmal messen und speichern, ohne Taster |
| `get_daten()` | Gesammelte Daten als Liste abrufen |

## Beispiele

- `beispiel_mlearn_ipad.py`: trainieren, bewerten, speichern (ohne Sensor)
- `beispiel_mlearn_ipad_sammeln.py`: eigene Farben mit AS7262 und Taster aufnehmen
- `beispiel_mlearn_ipad_erkennung.py`: Farben live mit gespeichertem Modell erkennen
- `beispiel_mlearn_ipad_gesten.py`: Gesten mit dem GY-61 einlernen und erkennen

`farben_ipad.csv` enthaelt 50 Messungen von Legosteinen:
1 = Weiss, 2 = Gelb, 5 = Rot, 7 = Gruen, 10 = Blau.

Um mit eigenen Daten zu trainieren, im Grundbeispiel `farben_ipad.csv` durch
`meine_farben.csv` ersetzen.

### Gesten erkennen mit dem GY-61
Das Programm sagt nacheinander vier Gesten an: Ruhe, Links-Rechts, Vor-Zurueck und
Auf-Ab. Jede Geste nach "Los!" etwa 8 Sekunden lang wiederholen, danach startet die
Erkennung. Ein Taster ist nicht noetig.

- Links-Rechts entspricht der X-Achse, Vor-Zurueck der Y-Achse und Auf-Ab der
  Z-Achse. Den Sensor beim Einlernen und Erkennen gleich halten.
- Gemessen wird, wie stark jede Achse schwankt. Eigene Gesten in `GESTEN` sollten
  sich deshalb in der Bewegungsrichtung oder Staerke unterscheiden.
- Die Daten werden in `gesten.json` gespeichert. Mit `NEU_LERNEN = False` startet
  das Programm beim naechsten Mal direkt mit der Erkennung.

### Random Forest
```python
model.train_forest(n_trees=3, max_depth=3)
print(model.predict_forest([79, 14, 104, 78, 374, 229]))
```

### Neuronales Netz
```python
model.train_netz(hidden=6, epochs=100)
print(model.predict_netz_wahrscheinlichkeiten([79, 14, 104, 78, 374, 229]))
```

### Am Computer trainieren, auf dem ESP32 erkennen
```python
# Am Computer mit nitbw_mlearn: model.save_model('modell.json', 'forest')
model = MLearn()
model.load_model('modell.json')
print(model.predict_forest([79, 14, 104, 78, 374, 229]))
```

### Hinweise / Fehlersuche
- **Speicherfehler (`MemoryError`):** Board neu starten und die Bibliothek als
  Erstes importieren. Danach weniger Messungen, kleinere `max_depth` oder weniger
  Baeume verwenden.
- **Sammeln, Trainieren und Erkennen** als getrennte Programme ausfuehren.
- **Daten weg:** Mit `spaltennamen` wird die CSV-Datei bei jedem Start neu angelegt.
  Fruehere Messungen vorher unter anderem Namen sichern.
- **Falsche Vorhersagen:** `target` pruefen und mehr Messungen aufnehmen.
- **Warnung beim Netz:** kleinere Lernrate versuchen, z. B. `train_netz(lr=0.005)`.

## Lizenz
MIT-Lizenz, siehe zentrale Datei `LICENSE` im Repository-Root.
