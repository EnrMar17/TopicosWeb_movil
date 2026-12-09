import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import cross_val_predict, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))
from uniformes.texto import UMBRAL_CONFIANZA, normalizar  # noqa: E402

DATOS = Path(__file__).resolve().parent / "datos"
ENTRENAMIENTO = DATOS / "preguntas_comprador.csv"
PRUEBA = DATOS / "preguntas_prueba.csv"
SALIDA = RAIZ / "backend" / "uniformes" / "modelo" / "modelo_asistente.joblib"
METRICAS = DATOS / "metricas_asistente.txt"

datos = pd.read_csv(ENTRENAMIENTO)
x = datos["texto"].map(normalizar)
y = datos["intencion"]


def nuevo_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, C=10, class_weight="balanced")),
    ])


x_entreno, x_apartado, y_entreno, y_apartado = train_test_split(
    x, y, test_size=0.25, random_state=42, stratify=y
)

modelo = nuevo_pipeline().fit(x_entreno, y_entreno)
exactitud_apartado = modelo.score(x_apartado, y_apartado)
reporte_apartado = classification_report(y_apartado, modelo.predict(x_apartado), zero_division=0)

validacion = cross_val_score(nuevo_pipeline(), x, y, cv=5)

prueba = pd.read_csv(PRUEBA)
x_prueba = prueba["texto"].map(normalizar)
prediccion = modelo.predict(x_prueba)
exactitud_prueba = (prediccion == prueba["intencion"]).mean()
errores = prueba[prediccion != prueba["intencion"]].assign(predicho=prediccion[prediccion != prueba["intencion"]])

# Efecto del umbral de confianza (con predicciones de validación cruzada, nunca vistas al entrenar).
probabilidades = cross_val_predict(nuevo_pipeline(), x, y, cv=5, method="predict_proba")
clases = np.array(sorted(y.unique()))
predicho_cv = clases[probabilidades.argmax(axis=1)]
confianza_cv = probabilidades.max(axis=1)
encabezado = ("Umbral", "se responde", "acierto de lo que responde", "fuera de dominio detectado")
tabla_umbral = [" | ".join(encabezado)]
for umbral in (0.0, 0.2, 0.3, 0.4, 0.5):
    responde = confianza_cv >= umbral
    final_cv = np.where(responde, predicho_cv, "no_se")
    fuera = (y == "no_se").to_numpy()
    celdas = (
        f"{umbral:.2f}",
        f"{responde.mean():.0%}",
        f"{(predicho_cv[responde] == y[responde]).mean():.1%}",
        f"{(final_cv[fuera] == 'no_se').mean():.0%}",
    )
    marca = "  <- el que usa el asistente" if abs(umbral - UMBRAL_CONFIANZA) < 1e-9 else ""
    tabla_umbral.append(" | ".join(c.ljust(len(e)) for c, e in zip(celdas, encabezado)).rstrip() + marca)

# El modelo final se entrena con todo el CSV.
final = nuevo_pipeline().fit(x, y)

lineas = [
    f"Frases de entrenamiento: {len(datos)} ({y.nunique()} intenciones)",
    f"Exactitud en el 25 % apartado del CSV: {exactitud_apartado:.1%}",
    f"Validación cruzada (5 pliegues): {validacion.mean():.1%} (+/- {validacion.std():.1%})",
    f"Exactitud en preguntas_prueba.csv ({len(prueba)} frases nuevas): {exactitud_prueba:.1%}",
    "",
    *tabla_umbral,
    "",
    "Reporte del 25 % apartado:",
    reporte_apartado,
]
if len(errores):
    lineas.append("Errores en preguntas_prueba.csv:")
    lineas.extend(f"  «{f.texto}»  esperado={f.intencion}  predicho={f.predicho}" for f in errores.itertuples())

informe = "\n".join(lineas)
print(informe)
METRICAS.write_text(informe + "\n", encoding="utf-8")

SALIDA.parent.mkdir(parents=True, exist_ok=True)
joblib.dump(final, SALIDA)
print("\nModelo guardado en", SALIDA)
