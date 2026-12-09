import math
import re

from .texto import sin_acentos

# palabra que escribe el comprador -> nombre como está en el catálogo
PRENDAS = {
    "sueter": "Suéter", "playera": "Playera polo", "polo": "Playera polo", "pantalon": "Pantalón",
    "falda": "Falda", "pants": "Pants deportivo", "short": "Short deportivo",
}
NIVELES = {
    "preescolar": "preescolar", "kinder": "preescolar", "primaria": "primaria",
    "secundaria": "secundaria", "prepa": "preparatoria",
}
GENEROS = {"nino": ("nino", "hijo", "sobrino", "nieto", "varon"), "nina": ("nina", "hija", "sobrina", "nieta")}

MEDIDAS = ("estatura_cm", "peso_kg", "edad_anios")
NUMERO = r"(\d{1,3}(?:[.,]\d{1,2})?)"


def _numero(texto):
    return float(texto.replace(",", "."))


def buscar_prenda(texto):
    plano = sin_acentos(texto)
    return next((nombre for clave, nombre in PRENDAS.items() if re.search(rf"\b{clave}", plano)), None)


def buscar_nivel(texto):
    plano = sin_acentos(texto)
    return next((valor for clave, valor in NIVELES.items() if re.search(rf"\b{clave}", plano)), None)


def _estatura(plano):
    patrones = (
        rf"{NUMERO}\s*(?:cm\b|centimetros?)",
        rf"\b(?:mide|estatura(?:\s+de)?)\s*(?:como\s+|unos\s+)?{NUMERO}",
        r"\b([12][.,]\d{1,2})\b(?!\s*(?:kg|kilo|ano))",  # «1.38», «1,38 m»
    )
    for patron in patrones:
        hallado = re.search(patron, plano)
        if hallado:
            valor = _numero(hallado.group(1))
            return round(valor * 100, 1) if valor < 3 else valor  # metros -> centímetros
    return None


def extraer(texto):
    plano = sin_acentos(texto)
    datos = {"prenda": buscar_prenda(texto), "nivel": buscar_nivel(texto), "estatura_cm": _estatura(plano)}

    peso = re.search(rf"{NUMERO}\s*(?:kg|kgs|kilos?|kilogramos?)\b", plano) or re.search(
        rf"\b(?:pesa|peso(?:\s+de)?)\s*(?:como\s+|unos\s+)?{NUMERO}", plano
    )
    datos["peso_kg"] = _numero(peso.group(1)) if peso else None

    edad = re.search(rf"{NUMERO}\s*(?:anos?|anitos)\b", plano) or re.search(rf"\bedad(?:\s+de)?\s*{NUMERO}", plano)
    datos["edad_anios"] = _numero(edad.group(1)) if edad else None

    for genero, palabras in GENEROS.items():
        if re.search(rf"\b(?:{'|'.join(palabras)})\b", plano):
            datos["genero"] = genero

    if re.search(r"\b(?:holgad[oa]|flojit?[oa]|suelt[oa])\b", plano):
        datos["ajuste"] = "holgado"
    elif re.search(r"\b(?:ajustad[oa]|pegad[oa]|entallad[oa])\b", plano):
        datos["ajuste"] = "ajustado"
    elif re.search(r"\bajuste normal\b", plano):
        datos["ajuste"] = "normal"

    if re.search(r"\bsin (?:espacio para )?(?:crecer|crecimiento)\b|\bno (?:quiero|necesito)\b.*\bcre[zc]", plano):
        datos["crecimiento"] = 0
    elif re.search(r"\b(?:crezca|crecer|creciendo|crecimiento)\b", plano):
        datos["crecimiento"] = 1

    return {clave: valor for clave, valor in datos.items() if valor is not None}


def limpiar_contexto(contexto):
    if not isinstance(contexto, dict):
        return {}
    permitidos = {
        "prenda": set(PRENDAS.values()), "nivel": set(NIVELES.values()),
        "genero": set(GENEROS), "ajuste": {"ajustado", "normal", "holgado"},
    }
    limpio = {}
    for clave, valor in contexto.items():
        if clave in permitidos:
            if isinstance(valor, str) and valor in permitidos[clave]:
                limpio[clave] = valor
        elif clave in MEDIDAS + ("crecimiento",):
            # El límite evita números gigantes; el rango fino lo valida la vista.
            if isinstance(valor, (int, float)) and -1000 < valor < 1000 and math.isfinite(valor):
                limpio[clave] = valor
    return limpio
