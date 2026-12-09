TALLAS = ("4", "6", "8", "10", "12", "14", "16", "CH", "M", "G")

# Tallas que se fabrican para el uniforme de cada nivel.
TALLAS_POR_NIVEL = {
    "preescolar": ("4", "6", "8"),
    "primaria": ("6", "8", "10", "12", "14"),
    "secundaria": ("10", "12", "14", "16", "CH", "M"),
    "preparatoria": ("14", "16", "CH", "M", "G"),
}

# Edades que se aceptan en cada nivel.
EDADES_POR_NIVEL = {
    "preescolar": (2, 7),
    "primaria": (5, 14),
    "secundaria": (11, 25),
    "preparatoria": (14, 25),
}

# Fuera de este rango lo más probable es un error de captura.
IMC_MINIMO, IMC_MAXIMO = 10, 45


def razon_rechazo(alumno):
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
    if talla not in TALLAS_POR_NIVEL[alumno["nivel"]]:
        return f"la talla {talla} no se fabrica para {alumno['nivel']}"
    if talla in agotadas:
        return f"la talla {talla} está agotada"
    return None


def orientacion_fuera_de_nivel(talla, alumno):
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
    indice = TALLAS.index(preferida)
    # Si la preferida es mayor que la mayor del nivel, bajar le vendería un uniforme chico.
    if indice > TALLAS.index(TALLAS_POR_NIVEL[alumno["nivel"]][-1]):
        return []
    pasos = (1,) if pide_holgura(alumno) else (1, -1)
    return [TALLAS[indice + paso] for paso in pasos if 0 <= indice + paso < len(TALLAS)]
