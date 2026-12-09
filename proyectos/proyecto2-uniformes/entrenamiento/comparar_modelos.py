import io
import time

import joblib
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import cross_val_score

from modelos import CARPETA, MODELOS, crear, separar

SALIDA = CARPETA / "datos" / "comparacion_modelos.txt"

# Caso del README: suéter de primaria, niña de 138 cm, 34 kg, 9.5 años, ajuste normal, con crecimiento.
CASO = pd.DataFrame([{
    "estatura_cm": 138, "peso_kg": 34, "edad_anios": 9.5, "crecimiento": 1,
    "genero": "nina", "nivel": "primaria", "ajuste": "normal",
}])

# Orden natural de las tallas (números de niño y luego letras), no alfabético.
ORDEN = ["4", "6", "8", "10", "12", "14", "16", "CH", "M", "G"]


def tamano_kb(modelo):
    memoria = io.BytesIO()
    joblib.dump(modelo, memoria, compress=3)
    return memoria.tell() / 1024


datos, x_entreno, x_prueba, y_entreno, y_prueba = separar()
tallas = [t for t in ORDEN if t in set(datos["talla_recomendada"])]
tallas += sorted(set(datos["talla_recomendada"]) - set(tallas))  # por si aparece una talla nueva

filas = []
recall = {}
matrices = {}
for clave, (nombre, _archivo) in MODELOS.items():
    print("Entrenando:", nombre)
    modelo = crear(clave)
    inicio = time.perf_counter()
    modelo.fit(x_entreno, y_entreno)
    segundos = time.perf_counter() - inicio

    prediccion = modelo.predict(x_prueba)
    exactitud = (prediccion == y_prueba).mean()
    # Validación cruzada solo sobre el 80 % de entrenamiento: el 20 % de prueba no se toca.
    pliegues = cross_val_score(crear(clave), x_entreno, y_entreno, cv=5)
    probabilidades = dict(zip(modelo.classes_, modelo.predict_proba(CASO)[0]))
    talla_caso = max(probabilidades, key=probabilidades.get)

    _p, r, _f, _s = precision_recall_fscore_support(y_prueba, prediccion, labels=tallas, zero_division=0)
    recall[clave] = r
    matrices[clave] = confusion_matrix(y_prueba, prediccion, labels=tallas)

    filas.append({
        "modelo": f"{clave} · {nombre}",
        "exactitud": f"{exactitud:.1%}",
        "validacion_cruzada": f"{pliegues.mean():.1%} ± {pliegues.std():.1%}",
        "tamano_joblib": f"{tamano_kb(modelo):,.0f} KB",
        "segundos_entrenando": f"{segundos:.1f}",
        "caso_estrella": f"talla {talla_caso} ({probabilidades[talla_caso]:.0%})",
    })

soporte = y_prueba.value_counts()
tabla_recall = pd.DataFrame(
    {"alumnos": [int(soporte.get(t, 0)) for t in tallas],
     **{clave: [f"{v:.0%}" for v in recall[clave]] for clave in MODELOS}},
    index=pd.Index(tallas, name="talla"),
)
tabla_matriz = pd.DataFrame(matrices["arbol"], index=tallas, columns=tallas)
tabla_matriz.index.name = "real \\ predicha"

# Los errores del árbol fuera de la diagonal, de más a menos frecuentes.
errores = [
    (int(matrices["arbol"][i][j]), real, predicha)
    for i, real in enumerate(tallas) for j, predicha in enumerate(tallas)
    if i != j and matrices["arbol"][i][j] > 0
]
errores.sort(reverse=True)
lineas_errores = "\n".join(f"  {n:>3} veces: era {real} y dijo {predicha}" for n, real, predicha in errores[:5])
total_errores = sum(n for n, _r, _p in errores)
vecinos = sum(n for n, real, predicha in errores if abs(tallas.index(real) - tallas.index(predicha)) == 1)
lineas_errores += (
    f"\n  En total se equivocó {total_errores} veces; {vecinos} ({vecinos / total_errores:.0%}) "
    "fueron con la talla de al lado y el resto, a dos tallas o más."
)

texto = (
    f"Comparación de modelos — {len(datos)} alumnos sintéticos, 80/20 estratificado (random_state=42)\n"
    "Validación cruzada: 5 pliegues sobre el 80 % de entrenamiento.\n"
    "Caso estrella: suéter de primaria, niña de 138 cm, 34 kg, 9.5 años, normal, con crecimiento.\n"
    "Los segundos dependen de la computadora; sirven para comparar entre sí.\n\n"
    f"{pd.DataFrame(filas).to_string(index=False)}\n\n"
    f"Recall por talla (de los alumnos que de verdad eran de esa talla, cuántos acertó cada modelo), "
    f"{len(y_prueba)} alumnos de prueba:\n\n"
    f"{tabla_recall.to_string()}\n\n"
    "Matriz de confusión del árbol (filas: talla real; columnas: la que dijo el modelo):\n\n"
    f"{tabla_matriz.to_string()}\n\n"
    "Errores más frecuentes del árbol:\n"
    f"{lineas_errores}\n"
)
print()
print(texto)
SALIDA.write_text(texto, encoding="utf-8")
print("Tabla guardada en", SALIDA)
