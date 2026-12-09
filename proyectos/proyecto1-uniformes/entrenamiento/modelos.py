from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

CARPETA = Path(__file__).resolve().parent
CSV = CARPETA / "datos" / "alumnos_tallas.csv"
CARPETA_MODELOS = CARPETA.parent / "backend" / "uniformes" / "modelo"

NUMERICAS = ["estatura_cm", "peso_kg", "edad_anios", "crecimiento"]
CATEGORICAS = ["genero", "nivel", "ajuste"]
OBJETIVO = "talla_recomendada"

# clave (la que usa la API) -> nombre para mostrar y archivo .joblib
MODELOS = {
    "arbol": ("Árbol de decisión", "modelo_tallas.joblib"),
    "bosque": ("Random Forest (100 árboles)", "modelo_bosque.joblib"),
    "red": ("Red neuronal MLP (64, 32)", "modelo_red.joblib"),
}


def _preparacion(escalar):
    return ColumnTransformer([
        ("numericas", StandardScaler() if escalar else "passthrough", NUMERICAS),
        ("categoricas", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS),
    ])


def crear(clave):
    if clave == "arbol":
        return Pipeline([
            ("preparacion", _preparacion(False)),
            ("arbol", DecisionTreeClassifier(max_depth=10, min_samples_leaf=5, random_state=42)),
        ])
    if clave == "bosque":
        # Con compress=3 pesa unos 5 MB.
        return Pipeline([
            ("preparacion", _preparacion(False)),
            ("bosque", RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)),
        ])
    if clave == "red":
        return Pipeline([
            ("preparacion", _preparacion(True)),
            ("red", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=800, random_state=42)),
        ])
    raise ValueError(f"modelo desconocido: {clave}")


def separar():
    datos = pd.read_csv(CSV)
    x = datos[NUMERICAS + CATEGORICAS]
    y = datos[OBJETIVO]
    return (datos, *train_test_split(x, y, test_size=0.2, stratify=y, random_state=42))
