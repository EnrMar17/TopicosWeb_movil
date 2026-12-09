import re
import unicodedata

# Folio: 8 caracteres hexadecimales con al menos un dígito.
FOLIO = re.compile(r"\b(?=[0-9A-F]*\d)[0-9A-F]{8}\b", re.IGNORECASE)


def sin_acentos(texto):
    separado = unicodedata.normalize("NFKD", (texto or "").casefold())
    return "".join(c for c in separado if not unicodedata.combining(c))


def sacar_folio(texto):
    coincidencia = FOLIO.search(texto or "")
    return coincidencia.group(0).upper() if coincidencia else None


def normalizar(texto):
    return FOLIO.sub(" folio ", (texto or "").strip())


# Por debajo de esta confianza el asistente dice que no entendió.
UMBRAL_CONFIANZA = 0.30
