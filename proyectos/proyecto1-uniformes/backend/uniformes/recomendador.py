"""Recomendador de talla: modelo + reglas del negocio."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from .reglas import TALLAS, alternativas, orientacion_fuera_de_nivel, razon_descarte, razon_rechazo

RUTA_MODELO = Path(__file__).resolve().parent / "modelo" / "modelo_tallas.joblib"

CAMPOS_NUMERICOS = ["estatura_cm", "peso_kg", "edad_anios", "crecimiento"]
CAMPOS_TEXTO = ["genero", "nivel", "ajuste"]
CAMPOS = CAMPOS_NUMERICOS + CAMPOS_TEXTO


class SinRecomendacion(Exception):
    """Las reglas no permiten recomendar. `codigo` es el estado HTTP que le corresponde."""

    def __init__(self, mensaje, codigo):
        super().__init__(mensaje)
        self.codigo = codigo


@dataclass(frozen=True)
class Sugerencia:
    """Lo único que la plataforma entiende del recomendador."""

    talla: str
    confianza: float
    preferida_por_modelo: str
    corregida_por_reglas: bool
    motivo: str
    ranking: list = field(default_factory=list)
    descartadas: list = field(default_factory=list)


class RecomendadorIA(ABC):
    @abstractmethod
    def sugerir(self, alumno: dict, agotadas=()) -> Sugerencia:
        pass


class RecomendadorArbol(RecomendadorIA):
    """El modelo responde probabilidades; la plataforma solo entiende Sugerencia."""

    def __init__(self, ruta=RUTA_MODELO):
        self._modelo = joblib.load(ruta)

    def sugerir(self, alumno, agotadas=()):
        rechazo = razon_rechazo(alumno)
        if rechazo:
            raise SinRecomendacion(rechazo, 422)

        datos = pd.DataFrame([alumno], columns=CAMPOS)
        probabilidades = self._modelo.predict_proba(datos)[0]
        confianzas = {str(t): float(p) for t, p in zip(self._modelo.classes_, probabilidades)}
        ranking = sorted(confianzas.items(), key=lambda par: -par[1])
        # Solo se muestran las tallas con probabilidad real (el árbol da 0 a casi todas).
        ranking_visible = [{"talla": t, "confianza": round(p, 4)} for t, p in ranking if p > 0]
        preferida, confianza_preferida = ranking[0]

        razon = razon_descarte(preferida, alumno, agotadas)
        if razon is None:
            return Sugerencia(
                talla=preferida,
                confianza=confianza_preferida,
                preferida_por_modelo=preferida,
                corregida_por_reglas=False,
                motivo=f"árbol de decisión, confianza {confianza_preferida:.0%}",
                ranking=ranking_visible,
            )

        descartadas = [{"talla": preferida, "confianza": round(confianza_preferida, 4), "razon": razon}]
        for talla in alternativas(preferida, alumno):
            razon_alternativa = razon_descarte(talla, alumno, agotadas)
            if razon_alternativa is None:
                direccion = "arriba" if TALLAS.index(talla) > TALLAS.index(preferida) else "abajo"
                return Sugerencia(
                    talla=talla,
                    confianza=confianzas.get(talla, 0.0),
                    preferida_por_modelo=preferida,
                    corregida_por_reglas=True,
                    motivo=(
                        f"el modelo prefería la talla {preferida} ({confianza_preferida:.0%}), pero {razon}; "
                        f"las reglas de la tienda eligieron la {talla}, una talla {direccion}"
                    ),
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


@lru_cache(maxsize=1)
def obtener_recomendador() -> RecomendadorIA:
    return RecomendadorArbol()
