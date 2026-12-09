from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from .reglas import TALLAS, alternativas, orientacion_fuera_de_nivel, razon_descarte, razon_rechazo

CARPETA_MODELOS = Path(__file__).resolve().parent / "modelo"

# clave -> (nombre, archivo .joblib)
MODELOS = {
    "arbol": ("árbol de decisión", "modelo_tallas.joblib"),
    "bosque": ("random forest", "modelo_bosque.joblib"),
    "red": ("red neuronal", "modelo_red.joblib"),
}
MODELO_PREDETERMINADO = "arbol"

CAMPOS_NUMERICOS = ["estatura_cm", "peso_kg", "edad_anios", "crecimiento"]
CAMPOS_TEXTO = ["genero", "nivel", "ajuste"]
CAMPOS = CAMPOS_NUMERICOS + CAMPOS_TEXTO


class SinRecomendacion(Exception):
    def __init__(self, mensaje, codigo):
        super().__init__(mensaje)
        self.codigo = codigo


@dataclass(frozen=True)
class Sugerencia:
    talla: str
    confianza: float
    preferida_por_modelo: str
    corregida_por_reglas: bool
    motivo: str
    modelo: str = MODELO_PREDETERMINADO
    ranking: list = field(default_factory=list)
    descartadas: list = field(default_factory=list)


class RecomendadorIA(ABC):
    @abstractmethod
    def sugerir(self, alumno: dict, agotadas=()) -> Sugerencia:
        pass


class RecomendadorModelo(RecomendadorIA):
    def __init__(self, clave=MODELO_PREDETERMINADO):
        self.clave = clave
        self.nombre, archivo = MODELOS[clave]
        self._modelo = joblib.load(CARPETA_MODELOS / archivo)

    def sugerir(self, alumno, agotadas=()):
        rechazo = razon_rechazo(alumno)
        if rechazo:
            raise SinRecomendacion(rechazo, 422)

        datos = pd.DataFrame([alumno], columns=CAMPOS)
        probabilidades = self._modelo.predict_proba(datos)[0]
        confianzas = {str(t): float(p) for t, p in zip(self._modelo.classes_, probabilidades)}
        ranking = sorted(confianzas.items(), key=lambda par: -par[1])
        # Solo las tallas con al menos 1 %.
        ranking_visible = [{"talla": t, "confianza": round(p, 4)} for t, p in ranking if p >= 0.01]
        preferida, confianza_preferida = ranking[0]

        razon = razon_descarte(preferida, alumno, agotadas)
        if razon is None:
            return Sugerencia(
                talla=preferida,
                confianza=round(confianza_preferida, 4),
                preferida_por_modelo=preferida,
                corregida_por_reglas=False,
                motivo=f"{self.nombre}, confianza {confianza_preferida:.0%}",
                modelo=self.clave,
                ranking=ranking_visible,
            )

        descartadas = [{"talla": preferida, "confianza": round(confianza_preferida, 4), "razon": razon}]
        for talla in alternativas(preferida, alumno):
            razon_alternativa = razon_descarte(talla, alumno, agotadas)
            if razon_alternativa is None:
                direccion = "arriba" if TALLAS.index(talla) > TALLAS.index(preferida) else "abajo"
                return Sugerencia(
                    talla=talla,
                    confianza=round(confianzas.get(talla, 0.0), 4),
                    preferida_por_modelo=preferida,
                    corregida_por_reglas=True,
                    motivo=(
                        f"el modelo prefería la talla {preferida} ({confianza_preferida:.0%}), pero {razon}; "
                        f"las reglas de la tienda eligieron la {talla}, una talla {direccion}"
                    ),
                    modelo=self.clave,
                    ranking=ranking_visible,
                    descartadas=descartadas,
                )
            descartadas.append({
                "talla": talla,
                "confianza": round(confianzas.get(talla, 0.0), 4),
                "razon": razon_alternativa,
            })

        orientacion = orientacion_fuera_de_nivel(preferida, alumno) or (
            f"{razon} y no hay una talla cercana que se pueda ofrecer; consulta en tienda"
        )
        raise SinRecomendacion(f"no hay una talla adecuada: {orientacion}", 409)


@lru_cache(maxsize=None)
def _cargar(clave) -> RecomendadorIA:
    return RecomendadorModelo(clave)


def obtener_recomendador(clave=MODELO_PREDETERMINADO) -> RecomendadorIA:
    return _cargar(clave)
