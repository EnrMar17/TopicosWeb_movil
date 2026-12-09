import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.tree import export_text

from modelos import CARPETA_MODELOS, MODELOS, crear, separar

datos, x_entreno, x_prueba, y_entreno, y_prueba = separar()
etiquetas = sorted(datos["talla_recomendada"].unique())
CARPETA_MODELOS.mkdir(parents=True, exist_ok=True)

for clave, (nombre, archivo) in MODELOS.items():
    print(f"\n===== {nombre} =====")
    modelo = crear(clave)
    modelo.fit(x_entreno, y_entreno)

    prediccion = modelo.predict(x_prueba)
    print(f"Exactitud: {(prediccion == y_prueba).mean():.1%}")
    print(classification_report(y_prueba, prediccion, digits=3, zero_division=0))
    print(pd.DataFrame(
        confusion_matrix(y_prueba, prediccion, labels=etiquetas),
        index=etiquetas, columns=etiquetas,
    ))

    if clave == "arbol":
        nombres = [n.split("__", 1)[1] for n in modelo.named_steps["preparacion"].get_feature_names_out()]
        print(export_text(modelo.named_steps["arbol"], feature_names=nombres, max_depth=3))

    # compress=3 para que el bosque pese menos.
    joblib.dump(modelo, CARPETA_MODELOS / archivo, compress=3)
    print("Modelo guardado en", CARPETA_MODELOS / archivo)
