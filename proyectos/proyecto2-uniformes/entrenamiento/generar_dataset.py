import argparse
import csv
import random
import sys
from pathlib import Path

# Las tallas y las que se fabrican por nivel salen de las reglas del servidor, para no tener dos copias.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from uniformes.reglas import TALLAS, TALLAS_POR_NIVEL  # noqa: E402

# Estatura (cm) por debajo de la cual aplica cada talla.
LIMITE_ESTATURA = (110, 121, 131, 141, 150, 158, 165, 172, 180, float("inf"))

NIVELES = (("preescolar", 0.12), ("primaria", 0.46), ("secundaria", 0.24), ("preparatoria", 0.18))
RANGO_EDAD = {"preescolar": (3, 6), "primaria": (6, 12), "secundaria": (12, 15), "preparatoria": (15, 18)}
GENEROS = (("nino", 0.5), ("nina", 0.5))
AJUSTES = (("ajustado", 0.15), ("normal", 0.65), ("holgado", 0.20))

# Estatura promedio por edad (interpolada). Edades: 3, 6, 9, 12, 15, 18.
EDADES_REF = (3, 6, 9, 12, 15, 18)
ESTATURA_REF = {
    "nino": (95, 115, 132, 149, 165, 172),
    "nina": (94, 114, 131, 150, 160, 162),
}

COLUMNAS = [
    "id_alumno", "estatura_cm", "peso_kg", "edad_anios", "genero", "nivel",
    "ajuste", "crecimiento", "talla_recomendada",
]


def elegir(rng, opciones):
    valores, pesos = zip(*opciones)
    return rng.choices(valores, weights=pesos, k=1)[0]


def interpolar(x, xs, ys):
    for i in range(len(xs) - 1):
        if x <= xs[i + 1]:
            fraccion = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + fraccion * (ys[i + 1] - ys[i])
    return ys[-1]


def imc_esperado(edad):
    if edad < 12:
        return 17.0
    if edad < 16:
        return 20.5
    return 22.0


def generar_alumno(rng):
    nivel = elegir(rng, NIVELES)
    genero = elegir(rng, GENEROS)
    minimo, maximo = RANGO_EDAD[nivel]
    edad = round(rng.uniform(minimo, maximo), 1)

    estatura = rng.gauss(interpolar(edad, EDADES_REF, ESTATURA_REF[genero]), 6)
    estatura = round(min(max(estatura, 85), 205), 1)

    # El IMC base crece con la edad; el 12 % de los alumnos tiene sobrepeso marcado.
    imc = rng.gauss(imc_esperado(edad), 2.3)
    if rng.random() < 0.12:
        imc += rng.uniform(3, 8)
    imc = min(max(imc, 12.5), 36)
    peso = round(imc * (estatura / 100) ** 2, 1)

    return {
        "estatura_cm": estatura,
        "peso_kg": peso,
        "edad_anios": edad,
        "genero": genero,
        "nivel": nivel,
        "ajuste": elegir(rng, AJUSTES),
        "crecimiento": int(rng.random() < 0.35),
    }


def talla_por_estatura(estatura):
    for indice, limite in enumerate(LIMITE_ESTATURA):
        if estatura < limite:
            return indice
    return len(TALLAS) - 1


def ajustar_a_nivel(indice, nivel):
    permitidas = [TALLAS.index(t) for t in TALLAS_POR_NIVEL[nivel]]
    return min(permitidas, key=lambda i: (abs(i - indice), i))


def recomendar(a, rng, ruido_etiqueta):
    indice = talla_por_estatura(a["estatura_cm"])

    imc = a["peso_kg"] / (a["estatura_cm"] / 100) ** 2
    exceso = imc - imc_esperado(a["edad_anios"])
    if exceso > 6:
        indice += 2
    elif exceso > 3:
        indice += 1

    if a["ajuste"] == "holgado":
        indice += 1
    elif a["ajuste"] == "ajustado" and exceso <= 0:
        indice -= 1

    if a["crecimiento"] and a["edad_anios"] <= 14:
        indice += 1

    indice = min(max(indice, 0), len(TALLAS) - 1)
    indice = ajustar_a_nivel(indice, a["nivel"])

    if rng.random() < ruido_etiqueta:
        vecinas = [
            TALLAS.index(t) for t in TALLAS_POR_NIVEL[a["nivel"]]
            if abs(TALLAS.index(t) - indice) == 1
        ]
        if vecinas:
            indice = rng.choice(vecinas)
    return TALLAS[indice]


def main():
    parser = argparse.ArgumentParser(description="Genera el dataset sintético de alumnos y tallas.")
    parser.add_argument("--filas", type=int, default=10000)
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("--ruido", type=float, default=0.04,
                        help="probabilidad de que la etiqueta sea una talla vecina (default 0.04)")
    parser.add_argument("--salida", default=str(Path(__file__).resolve().parent / "datos" / "alumnos_tallas.csv"))
    args = parser.parse_args()

    rng = random.Random(args.semilla)
    destino = Path(args.salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    with open(destino, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
        escritor.writeheader()
        for numero in range(1, args.filas + 1):
            alumno = generar_alumno(rng)
            alumno["talla_recomendada"] = recomendar(alumno, rng, args.ruido)
            alumno["id_alumno"] = f"ALU-{numero:06d}"
            escritor.writerow(alumno)

    print(f"{args.filas} filas escritas en {destino}")


if __name__ == "__main__":
    main()
