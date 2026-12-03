"""
NIT Bibliothek: MLEARN_IPAD - Schlanke ML-Algorithmen
Fuer ESP32 mit MicroPython

Version:    1.0.0
Autor:      Stephan Juchem, Volker Rust / nitbw
Lizenz:     MIT (siehe LICENSE)
Erstellt:   2026-12

Verkleinerte Fassung von nitbw_mlearn fuer die Uebertragung vom iPad per
Bluetooth: kNN, Decision Tree, Random Forest und ein kleines neuronales Netz.
"""

import math
import json
from array import array

_seed = 42


def _rand_int(n):
    """Zufallszahl von 0 bis n-1."""
    global _seed
    _seed = (_seed * 1103515245 + 12345) & 0x7FFFFFFF
    return _seed % n


def _zaehle(labels):
    """Zaehlt, wie oft jedes Label vorkommt."""
    anzahl = {}
    for l in labels:
        anzahl[l] = anzahl.get(l, 0) + 1
    return anzahl


def _mehrheit(labels):
    """Gibt das haeufigste Label zurueck."""
    anzahl = _zaehle(labels)
    return max(anzahl, key=anzahl.get)


def _unreinheit(anzahl):
    """Gini-Index einer Gruppe, gewichtet mit ihrer Groesse."""
    n = sum(anzahl.values())
    return n - sum(c * c for c in anzahl.values()) / n


def _skaliere(features, mn, mx):
    """Skaliert Features auf 0 bis 1."""
    return [(f - a) / (b - a) if b != a else 0.0
            for f, a, b in zip(features, mn, mx)]


class MLearn:
    """
    Bietet ML-Verfahren fuer kleine Datensaetze bei wenig Speicher.

    Unterstuetzte Hardware:
    - ESP32 mit MicroPython

    Schnittstelle: Dateisystem (CSV) oder direkte Dateneingabe
    """

    def __init__(self, k=3, lr=0.02, epochs=200):
        """k: Nachbarn fuer kNN, lr/epochs: Lernrate/Durchlaeufe fuer das Netz."""
        self.k = k
        self.lr = lr
        self.epochs = epochs
        self.data = []      # Liste von (features, label)
        self.min_values = None
        self.max_values = None
        self.tree = []
        self.forest = []
        self.netz = None

    # --- Daten ---

    def load_csv(self, filename, separator=',', target=0):
        """Laedt eine CSV-Datei mit Kopfzeile. target: Spalte des Labels."""
        with open(filename) as f:
            f.readline()
            for zeile in f:
                if zeile.strip():
                    werte = [float(w) for w in zeile.split(separator)]
                    label = werte.pop(target)
                    self.add_sample(werte, label)

    def add_sample(self, features, label):
        """Fuegt einen Datenpunkt hinzu."""
        # array('f') braucht viel weniger RAM als eine Liste
        self.data.append((array('f', features), float(label)))

    def clear_data(self):
        """Loescht alle Trainingsdaten."""
        self.data = []

    def split_data(self, anteil_test=0.2, seed=42):
        """Mischt die Daten und gibt (train, test) zurueck."""
        global _seed
        _seed = seed
        d = self.data[:]
        for i in range(len(d) - 1, 0, -1):
            j = _rand_int(i + 1)
            d[i], d[j] = d[j], d[i]
        n = max(1, int(len(d) * anteil_test))
        return d[n:], d[:n]

    def _grenzen(self):
        """Kleinster und groesster Wert je Feature."""
        self._pruefe(self.data)
        mn = list(self.data[0][0])
        mx = mn[:]
        for x, _ in self.data:
            for i, w in enumerate(x):
                mn[i] = min(mn[i], w)
                mx[i] = max(mx[i], w)
        return mn, mx

    def _pruefe(self, wert):
        if not wert:
            raise ValueError("Daten oder trainiertes Modell fehlen.")

    # --- Bewertung ---

    def accuracy(self, test_data, predict_fn):
        """Anteil richtiger Vorhersagen (0.0 bis 1.0)."""
        if not test_data:
            return 0.0
        return sum(predict_fn(x) == l for x, l in test_data) / len(test_data)

    def konfusionsmatrix(self, test_data, predict_fn):
        """Zeigt, welche Klassen verwechselt werden."""
        paare = _zaehle((l, predict_fn(x)) for x, l in test_data)
        labels = sorted(set(l for paar in paare for l in paar))
        print("Zeile=echt, Spalte=vorhergesagt")
        print("      " + "".join("{:>5.0f}".format(l) for l in labels))
        for echt in labels:
            print("{:>5.0f} ".format(echt) + "".join(
                "{:>5d}".format(paare.get((echt, p), 0)) for p in labels))

    # --- kNN: Die k naechsten Nachbarn stimmen ab ---

    def train_knn(self):
        """Berechnet die Wertebereiche fuer die Skalierung."""
        self.min_values, self.max_values = self._grenzen()

    def predict_knn(self, features):
        """Vorhersage per kNN."""
        self._pruefe(self.min_values)
        mn, mx = self.min_values, self.max_values
        q = _skaliere(features, mn, mx)
        nachbarn = []
        for x, label in self.data:
            d = sum((a - b) ** 2 for a, b in zip(q, _skaliere(x, mn, mx)))
            nachbarn.append((d, label))
            if len(nachbarn) > self.k:
                # Nur die k naechsten behalten, das spart RAM
                nachbarn.remove(max(nachbarn))
        return _mehrheit(l for _, l in nachbarn)

    # --- Decision Tree: Ja/Nein-Fragen zu den Features ---

    def train_tree(self, max_depth=3):
        """Trainiert einen Entscheidungsbaum."""
        self._pruefe(self.data)
        self.tree = []
        self._baue(self.tree, self.data, max_depth)

    def _baue(self, baum, data, tiefe):
        """Haengt einen Knoten samt Aesten an, gibt seinen Index zurueck."""
        knoten = {"feature": None, "threshold": None,
                  "left": None, "right": None, "label": None}
        idx = len(baum)
        baum.append(knoten)
        split = None
        if tiefe > 0 and len(set(l for _, l in data)) > 1:
            split = self._bester_split(data)
        if split is None:
            knoten["label"] = _mehrheit(l for _, l in data)
            return idx
        f, t = split
        knoten["feature"] = f
        knoten["threshold"] = t
        knoten["left"] = self._baue(baum, [d for d in data if d[0][f] <= t], tiefe - 1)
        knoten["right"] = self._baue(baum, [d for d in data if d[0][f] > t], tiefe - 1)
        return idx

    def _bester_split(self, data):
        """Sucht Feature und Schwelle mit der kleinsten Unreinheit."""
        bester = None
        best_g = None
        for f in range(len(data[0][0])):
            # Der groesste Wert trennt nichts ab, daher [:-1]
            for t in sorted(set(d[0][f] for d in data))[:-1]:
                g = (_unreinheit(_zaehle(l for x, l in data if x[f] <= t)) +
                     _unreinheit(_zaehle(l for x, l in data if x[f] > t)))
                if best_g is None or g < best_g:
                    best_g = g
                    bester = (f, t)
        return bester

    def _frage(self, baum, features):
        """Laeuft durch den Baum bis zum Blatt."""
        k = baum[0]
        while k["label"] is None:
            k = baum[k["left" if features[k["feature"]] <= k["threshold"] else "right"]]
        return k["label"]

    def predict_tree(self, features):
        """Vorhersage per Entscheidungsbaum."""
        self._pruefe(self.tree)
        return self._frage(self.tree, features)

    def print_tree(self, node_index=0, depth=0, feature_namen=None):
        """Gibt die Regeln des Baums als Text aus."""
        self._pruefe(self.tree)
        k = self.tree[node_index]
        rand = "  " * depth
        if k["label"] is not None:
            print("{}-> Label: {}".format(rand, k["label"]))
            return
        f = k["feature"]
        name = feature_namen[f] if feature_namen else "feature[{}]".format(f)
        print("{}if {} <= {}:".format(rand, name, k["threshold"]))
        self.print_tree(k["left"], depth + 1, feature_namen)
        print("{}else:".format(rand))
        self.print_tree(k["right"], depth + 1, feature_namen)

    # --- Random Forest: Mehrere Baeume stimmen ab ---

    def train_forest(self, n_trees=3, max_depth=3, seed=42):
        """Trainiert mehrere Baeume auf zufaelligen Stichproben."""
        global _seed
        self._pruefe(self.data)
        n = len(self.data)
        self.forest = []
        for i in range(n_trees):
            _seed = seed + i * 7
            baum = []
            self._baue(baum, [self.data[_rand_int(n)] for _ in range(n)], max_depth)
            self.forest.append(baum)

    def predict_forest(self, features):
        """Vorhersage per Random Forest."""
        self._pruefe(self.forest)
        return _mehrheit(self._frage(b, features) for b in self.forest)

    # --- Neuronales Netz: 1 Hidden Layer, ReLU und Softmax ---

    def _vorwaerts(self, features):
        """Gibt (Eingabe, Hidden-Ausgaben, Wahrscheinlichkeiten) zurueck."""
        n = self.netz
        x = _skaliere(features, n["nn_min"], n["nn_max"])
        hid = [max(0.0, b + sum(x[i] * n["w1"][i][h] for i in range(len(x))))
               for h, b in enumerate(n["b1"])]
        out = [b + sum(hid[h] * n["w2"][h][o] for h in range(len(hid)))
               for o, b in enumerate(n["b2"])]
        m = max(out)
        out = [math.exp(o - m) for o in out]
        s = sum(out)
        return x, hid, [o / s for o in out]

    def train_netz(self, hidden=8, epochs=None, lr=None):
        """Trainiert das Netz mit Backpropagation."""
        global _seed
        _seed = 42
        epochs = epochs or self.epochs
        lr = lr or self.lr
        mn, mx = self._grenzen()
        labels = sorted(set(l for _, l in self.data))
        n_out = len(labels)

        def zufall(zeilen, spalten):
            return [[_rand_int(1000) / 1000 - 0.5 for _ in range(spalten)]
                    for _ in range(zeilen)]

        w1 = zufall(len(mn), hidden)
        w2 = zufall(hidden, n_out)
        b1 = [0.0] * hidden
        b2 = [0.0] * n_out
        self.netz = {"w1": w1, "b1": b1, "w2": w2, "b2": b2,
                     "labels": labels, "nn_min": mn, "nn_max": mx}

        for epoche in range(1, epochs + 1):
            loss = 0.0
            for features, label in self.data:
                x, hid, d_out = self._vorwaerts(features)
                ziel = labels.index(label)
                loss -= math.log(max(d_out[ziel], 1e-15))
                d_out[ziel] -= 1.0  # Fehler = Wahrscheinlichkeit - Ziel
                for h in range(hidden):
                    if hid[h] <= 0:
                        continue  # ReLU aus: Neuron lernt hier nichts
                    d = 0.0
                    for o in range(n_out):
                        d += d_out[o] * w2[h][o]
                        w2[h][o] -= lr * d_out[o] * hid[h]
                    for i in range(len(x)):
                        w1[i][h] -= lr * d * x[i]
                    b1[h] -= lr * d
                for o in range(n_out):
                    b2[o] -= lr * d_out[o]
            loss /= len(self.data)
            if epoche % 10 == 0:
                print("Epoche {}/{}: Loss = {:.4f}".format(epoche, epochs, loss))
        if n_out > 1 and not loss < math.log(n_out):
            print("WARNUNG: Netz nicht besser als Raten, kleinere lr versuchen.")

    def predict_netz_wahrscheinlichkeiten(self, features):
        """Wahrscheinlichkeit je Klasse als Dictionary."""
        self._pruefe(self.netz)
        return dict(zip(self.netz["labels"], self._vorwaerts(features)[2]))

    def predict_netz(self, features):
        """Vorhersage per neuronalem Netz."""
        p = self.predict_netz_wahrscheinlichkeiten(features)
        return max(p, key=p.get)

    # --- Speichern und Laden (Format wie nitbw_mlearn) ---

    def save_model(self, filename, model_type='tree'):
        """Speichert 'tree', 'forest', 'knn' oder 'netz' als JSON."""
        if model_type == 'knn':
            self._pruefe(self.min_values)
            modell = {"data": [(list(x), l) for x, l in self.data], "k": self.k,
                      "min_values": self.min_values, "max_values": self.max_values}
        elif model_type == 'netz':
            self._pruefe(self.netz)
            modell = dict(self.netz)
        elif model_type in ('tree', 'forest'):
            modell = {model_type: getattr(self, model_type)}
            self._pruefe(modell[model_type])
        else:
            raise ValueError("Unbekannter Modelltyp: {}".format(model_type))
        modell["type"] = model_type
        with open(filename, 'w') as f:
            json.dump(modell, f)

    def load_model(self, filename):
        """Laedt ein Modell und gibt seinen Typ zurueck."""
        with open(filename) as f:
            modell = json.load(f)
        typ = modell["type"]
        if typ == 'knn':
            self.clear_data()
            for x, l in modell["data"]:
                self.add_sample(x, l)
            self.k = modell["k"]
            self.min_values = modell["min_values"]
            self.max_values = modell["max_values"]
        elif typ == 'netz':
            self.netz = modell
        elif typ in ('tree', 'forest'):
            setattr(self, typ, modell[typ])
        else:
            raise ValueError("Unbekannter Modelltyp: {}".format(typ))
        return typ
