"""
Beispiel fuer NIT Bibliothek: MLEARN_IPAD
Zeigt: Modelle trainieren, vergleichen und speichern
Hardware: ESP32 (kein Sensor noetig), Datei farben_ipad.csv auf dem Board
"""

from nitbw_mlearn_ipad import MLearn

# --- Initialisierung ---
KANAELE = ['violett', 'blau', 'gruen', 'gelb', 'orange', 'rot']

model = MLearn(k=3)
model.load_csv('farben_ipad.csv', target=6)
train, test = model.split_data(anteil_test=0.2)
model.data = train
print("Training: {}, Test: {}".format(len(train), len(test)))

# --- Hauptprogramm ---
model.train_knn()
print("kNN:  {:.0f} %".format(model.accuracy(test, model.predict_knn) * 100))

model.train_tree(max_depth=4)
print("Baum: {:.0f} %".format(model.accuracy(test, model.predict_tree) * 100))
model.print_tree(feature_namen=KANAELE)
model.konfusionsmatrix(test, model.predict_tree)

model.save_model('modell.json', 'tree')
print("Gespeichert: modell.json")
