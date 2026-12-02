"""Reglas del negocio: lo que el modelo no puede garantizar por sí solo.

El árbol sugiere la talla que mejor le queda al alumno. Estas reglas deciden si los datos
tienen sentido, si esa talla se puede vender y, si no se puede, cuál ofrecer en su lugar.

  1. La edad debe corresponder al nivel escolar de la prenda. En secundaria y preparatoria el
     rango es más amplio, porque hay alumnos que regresan a estudiar o empiezan tarde.
  2. La estatura y el peso deben formar una combinación creíble (índice de masa corporal).
  3. Si la talla preferida no se puede vender, primero se prueba una talla arriba.
     Solo se baja si no se pidió holgura (ni crecimiento ni ajuste holgado).
  4. Nunca se ofrece una talla a más de una de distancia de la preferida, y si la preferida
     es mayor que la mayor que se fabrica para el nivel no se baja a una más chica: se manda
     a consultar en tienda.
  5. Toda corrección se explica con palabras.
"""

TALLAS = ("4", "6", "8", "10", "12", "14", "16", "CH", "M", "G")

# Tallas que se fabrican para el uniforme de cada nivel.
TALLAS_POR_NIVEL = {
    "preescolar": ("4", "6", "8"),
    "primaria": ("6", "8", "10", "12", "14"),
    "secundaria": ("10", "12", "14", "16", "CH", "M"),
    "preparatoria": ("14", "16", "CH", "M", "G"),
}

# Edades que se atienden en cada nivel. Preescolar es la del dataset más un año de margen; primaria
# llega a los 14 porque hay quien se inscribe tarde; secundaria y preparatoria llegan hasta los 25
# años (el máximo que acepta la API). La edad casi no cambia la talla: la deciden la estatura y el peso.
EDADES_POR_NIVEL = {
    "preescolar": (2, 7),
    "primaria": (5, 14),
    "secundaria": (11, 25),
    "preparatoria": (14, 25),
}

# Fuera de este rango lo más probable es un error de captura.
IMC_MINIMO, IMC_MAXIMO = 10, 45


def razon_rechazo(alumno):
    """Reglas 1 y 2: por qué no se debe recomendar con estos datos, o None si son válidos."""
    minimo, maximo = EDADES_POR_NIVEL[alumno["nivel"]]
    if not (minimo <= alumno["edad_anios"] <= maximo):
        return (
            f"la edad {alumno['edad_anios']:g} no corresponde a {alumno['nivel']} "
            f"(de {minimo} a {maximo} años); revisa la edad o elige la prenda de otro nivel"
        )
    imc = alumno["peso_kg"] / (alumno["estatura_cm"] / 100) ** 2
    if not (IMC_MINIMO <= imc <= IMC_MAXIMO):
        return (
            f"la estatura {alumno['estatura_cm']:g} cm y el peso {alumno['peso_kg']:g} kg "
            "no forman una combinación creíble; revisa las medidas"
        )
    return None


def razon_descarte(talla, alumno, agotadas=()):
    """Devuelve por qué la talla no se puede vender, o None si es posible."""
    if talla not in TALLAS_POR_NIVEL[alumno["nivel"]]:
        return f"la talla {talla} no se fabrica para {alumno['nivel']}"
    if talla in agotadas:
        return f"la talla {talla} está agotada"
    return None


def orientacion_fuera_de_nivel(talla, alumno):
    """Qué decirle al comprador cuando la talla de sus medidas no se fabrica en ese nivel.

    Devuelve None si la talla sí se fabrica para el nivel. No sugiere otro nivel: cada escuela
    maneja el suyo, y el uniforme de otro nivel no le serviría.
    """
    nivel = alumno["nivel"]
    propias = TALLAS_POR_NIVEL[nivel]
    if talla in propias:
        return None
    es_mayor = TALLAS.index(talla) > TALLAS.index(propias[-1])
    limite = f"llegan hasta la {propias[-1]}" if es_mayor else f"empiezan en la {propias[0]}"
    return (
        f"las medidas corresponden a la talla {talla}, pero en {nivel} las tallas {limite}. "
        "Revisa las medidas o consulta en tienda si pueden hacer una talla especial"
    )

def pide_holgura(alumno):
    return bool(alumno["crecimiento"]) or alumno["ajuste"] == "holgado"


def alternativas(preferida, alumno):
    """Reglas 3 y 4: tallas que se pueden ofrecer en lugar de la preferida, en orden."""
    indice = TALLAS.index(preferida)
    # Si la preferida es mayor que la mayor del nivel, bajar le vendería un uniforme chico.
    if indice > TALLAS.index(TALLAS_POR_NIVEL[alumno["nivel"]][-1]):
        return []
    pasos = (1,) if pide_holgura(alumno) else (1, -1)
    return [TALLAS[indice + paso] for paso in pasos if 0 <= indice + paso < len(TALLAS)]
