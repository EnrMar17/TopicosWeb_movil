"""Entrena el árbol de decisión que recomienda la talla de uniforme.

Mismo flujo visto en clase (dataset -> entrenar -> guardar .joblib), adaptado
a las columnas de alumnos. Se corre una vez; la API solo carga el archivo.

Uso (desde la carpeta del proyecto):
    python entrenamiento/entrenar_arbol.py
"""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier, export_text

RAIZ = Path(__file__).resolve().parent.parent
CSV = Path(__file__).resolve().parent / "datos" / "alumnos_tallas.csv"
SALIDA = RAIZ / "backend" / "uniformes" / "modelo" / "modelo_tallas.joblib"

NUMERICAS = ["estatura_cm", "peso_kg", "edad_anios", "crecimiento"]
CATEGORICAS = ["genero", "nivel", "ajuste"]
OBJETIVO = "talla_recomendada"

datos = pd.read_csv(CSV)

x = datos[NUMERICAS + CATEGORICAS]
y = datos[OBJETIVO]

x_entreno, x_prueba, y_entreno, y_prueba = train_test_split(
    x, y, test_size=0.2, stratify=y, random_state=42
)

preparacion = ColumnTransformer([
    ("numericas", "passthrough", NUMERICAS),
    ("categoricas", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS),
])

modelo = Pipeline([
    ("preparacion", preparacion),
    ("arbol", DecisionTreeClassifier(max_depth=10, min_samples_leaf=5, random_state=42)),
])

modelo.fit(x_entreno, y_entreno)

prediccion = modelo.predict(x_prueba)
print(f"Exactitud: {(prediccion == y_prueba).mean():.1%}")
print(classification_report(y_prueba, prediccion, digits=3, zero_division=0))

etiquetas = sorted(y.unique())
print(pd.DataFrame(
    confusion_matrix(y_prueba, prediccion, labels=etiquetas),
    index=etiquetas, columns=etiquetas,
))

nombres = [n.split("__", 1)[1] for n in modelo.named_steps["preparacion"].get_feature_names_out()]
print(export_text(modelo.named_steps["arbol"], feature_names=nombres, max_depth=3))

SALIDA.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(modelo, SALIDA)
print("Modelo guardado en", SALIDA)
