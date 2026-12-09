import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .asistente import LIMITE_PRODUCTOS, obtener_asistente
from .recomendador import MODELO_PREDETERMINADO, MODELOS, SinRecomendacion, obtener_recomendador
from .repositorio import RepositorioCatalogo, RepositorioPedidos

catalogo = RepositorioCatalogo()
pedidos = RepositorioPedidos()

GENEROS = ("nino", "nina")
AJUSTES = ("ajustado", "normal", "holgado")

# (minimo, maximo) razonables para que el modelo no reciba datos absurdos.
RANGOS = {"estatura_cm": (60, 220), "peso_kg": (8, 200), "edad_anios": (2, 25)}


def _json(datos, status=200):
    return JsonResponse(datos, status=status, json_dumps_params={"ensure_ascii": False})


def _prenda_a_dict(prenda):
    return {
        "id": prenda.id,
        "nombre": prenda.nombre,
        "descripcion": prenda.descripcion,
        "nivel": prenda.nivel,
        "precio_mxn": float(prenda.precio_mxn),
    }


def _pedido_a_dict(pedido):
    return {
        "folio": pedido.folio,
        "estado": pedido.estado,
        "creado_en": pedido.creado_en.isoformat(),
        "prenda": _prenda_a_dict(pedido.prenda),
        "nombre_alumno": pedido.nombre_alumno,
        "alumno": {
            "estatura_cm": pedido.estatura_cm,
            "peso_kg": pedido.peso_kg,
            "edad_anios": pedido.edad_anios,
            "genero": pedido.genero,
            "nivel": pedido.nivel,
            "ajuste": pedido.ajuste,
            "crecimiento": pedido.crecimiento,
        },
        "modelo": pedido.modelo,
        "talla": pedido.talla,
        "confianza": pedido.confianza,
        "preferida_por_modelo": pedido.preferida_por_modelo,
        "corregida_por_reglas": pedido.corregida_por_reglas,
        "motivo": pedido.motivo,
        "ranking": pedido.ranking,
        "descartadas": pedido.descartadas,
    }


def estado(request):
    return _json({"servicio": "uniformes", "version": 1})


@require_GET
def listar_modelos(request):
    return _json({"modelos": [
        {"clave": clave, "nombre": nombre, "predeterminado": clave == MODELO_PREDETERMINADO}
        for clave, (nombre, _archivo) in MODELOS.items()
    ]})


@require_GET
def listar_catalogo(request):
    texto = (request.GET.get("q") or "").strip()
    nivel = (request.GET.get("nivel") or "").strip()
    prendas = catalogo.listar(texto, nivel)
    return _json({"prendas": [_prenda_a_dict(p) for p in prendas]})


@require_GET
def detalle_prenda(request, prenda_id):
    prenda = catalogo.obtener(prenda_id)
    if prenda is None:
        return _json({"error": "prenda no encontrada"}, status=404)
    datos = _prenda_a_dict(prenda)
    datos["existencias"] = [
        {"talla": e.talla, "cantidad": e.cantidad} for e in catalogo.existencias(prenda)
    ]
    return _json(datos)


def _leer_alumno(cuerpo, nivel):
    campos = ["estatura_cm", "peso_kg", "edad_anios", "genero", "ajuste"]
    faltantes = [c for c in campos if c not in cuerpo]
    if faltantes:
        return None, {"error": "faltan campos", "campos": faltantes}

    alumno = {}
    for campo, (minimo, maximo) in RANGOS.items():
        try:
            valor = float(cuerpo[campo])
        except (TypeError, ValueError, OverflowError):
            return None, {"error": f"el campo {campo} debe ser un número"}
        if not (minimo <= valor <= maximo):
            return None, {"error": f"el campo {campo} debe estar entre {minimo} y {maximo}"}
        alumno[campo] = valor

    if cuerpo["genero"] not in GENEROS:
        return None, {"error": "genero debe ser uno de: " + ", ".join(GENEROS)}
    if cuerpo["ajuste"] not in AJUSTES:
        return None, {"error": "ajuste debe ser uno de: " + ", ".join(AJUSTES)}

    alumno["genero"] = cuerpo["genero"]
    alumno["ajuste"] = cuerpo["ajuste"]
    alumno["nivel"] = nivel
    crecimiento = cuerpo.get("crecimiento", 0)
    if crecimiento not in (0, 1, True, False):
        return None, {"error": "crecimiento debe ser 0 o 1"}
    alumno["crecimiento"] = int(crecimiento)
    return alumno, None


def _calcular(request):
    try:
        cuerpo = json.loads(request.body)
    except (ValueError, RecursionError):  # mal formado, no UTF-8 o demasiado anidado
        return None, _json({"error": "el cuerpo debe ser JSON"}, status=400)
    if not isinstance(cuerpo, dict):
        return None, _json({"error": "el cuerpo debe ser un objeto JSON"}, status=400)

    prenda_id = cuerpo.get("prenda_id")
    if not isinstance(prenda_id, int) or isinstance(prenda_id, bool):
        return None, _json({"error": "prenda_id debe ser un número entero"}, status=400)
    prenda = catalogo.obtener(prenda_id)
    if prenda is None:
        return None, _json({"error": "prenda_id no existe"}, status=400)

    alumno, error = _leer_alumno(cuerpo, prenda.nivel)
    if error:
        return None, _json(error, status=400)

    # Opcional: si no viene, se usa el árbol.
    modelo = cuerpo.get("modelo", MODELO_PREDETERMINADO)
    if not isinstance(modelo, str) or modelo not in MODELOS:
        return None, _json({"error": "modelo debe ser uno de: " + ", ".join(MODELOS)}, status=400)

    try:
        sugerencia = obtener_recomendador(modelo).sugerir(alumno, catalogo.tallas_agotadas(prenda))
    except SinRecomendacion as error:
        return None, _json({"error": str(error)}, status=error.codigo)
    return (prenda, cuerpo, alumno, sugerencia), None


def _recomendacion_a_dict(prenda, alumno, sugerencia):
    return {
        "prenda": _prenda_a_dict(prenda),
        "alumno": {
            "estatura_cm": alumno["estatura_cm"],
            "peso_kg": alumno["peso_kg"],
            "edad_anios": alumno["edad_anios"],
            "genero": alumno["genero"],
            "nivel": alumno["nivel"],
            "ajuste": alumno["ajuste"],
            "crecimiento": bool(alumno["crecimiento"]),
        },
        "modelo": sugerencia.modelo,
        "talla": sugerencia.talla,
        "confianza": sugerencia.confianza,
        "preferida_por_modelo": sugerencia.preferida_por_modelo,
        "corregida_por_reglas": sugerencia.corregida_por_reglas,
        "motivo": sugerencia.motivo,
        "ranking": sugerencia.ranking,
        "descartadas": sugerencia.descartadas,
    }


@csrf_exempt
@require_POST
def recomendar(request):
    resultado, error = _calcular(request)
    if error:
        return error
    prenda, _cuerpo, alumno, sugerencia = resultado
    return _json(_recomendacion_a_dict(prenda, alumno, sugerencia))


@csrf_exempt
@require_POST
def crear_pedido(request):
    resultado, error = _calcular(request)
    if error:
        return error
    prenda, cuerpo, alumno, sugerencia = resultado

    pedido = pedidos.crear(
        prenda=prenda,
        nombre_alumno=str(cuerpo.get("nombre_alumno") or "")[:80],
        estatura_cm=alumno["estatura_cm"],
        peso_kg=alumno["peso_kg"],
        edad_anios=alumno["edad_anios"],
        genero=alumno["genero"],
        nivel=alumno["nivel"],
        ajuste=alumno["ajuste"],
        crecimiento=bool(alumno["crecimiento"]),
        modelo=sugerencia.modelo,
        talla=sugerencia.talla,
        confianza=sugerencia.confianza,
        preferida_por_modelo=sugerencia.preferida_por_modelo,
        corregida_por_reglas=sugerencia.corregida_por_reglas,
        motivo=sugerencia.motivo,
        ranking=sugerencia.ranking,
        descartadas=sugerencia.descartadas,
    )
    return _json(_pedido_a_dict(pedido), status=201)


@require_GET
def pedido_por_folio(request, folio):
    pedido = pedidos.por_folio(folio.upper())
    if pedido is None:
        return _json({"error": "folio no encontrado"}, status=404)
    return _json(_pedido_a_dict(pedido))


MAX_MENSAJE = 500


class TiendaParaAsistente:
    def pedido(self, folio):
        pedido = pedidos.por_folio(folio)
        return _pedido_a_dict(pedido) if pedido else None

    def productos(self, prenda, nivel):
        return [_prenda_a_dict(p) for p in catalogo.listar(prenda, nivel)[:LIMITE_PRODUCTOS]]

    def existencias(self, prenda_id):
        return [
            {"talla": e.talla, "cantidad": e.cantidad}
            for e in catalogo.existencias(catalogo.obtener(prenda_id))
        ]

    def recomendar(self, prenda_id, datos):
        prenda = catalogo.obtener(prenda_id)
        alumno, error = _leer_alumno(datos, prenda.nivel)
        if error:
            return error
        try:
            sugerencia = obtener_recomendador().sugerir(alumno, catalogo.tallas_agotadas(prenda))
        except SinRecomendacion as error:
            return {"error": str(error)}
        return {
            "talla": sugerencia.talla,
            "confianza": sugerencia.confianza,
            "corregida": sugerencia.corregida_por_reglas,
            "motivo": sugerencia.motivo,
        }


@csrf_exempt
@require_POST
def asistente(request):
    try:
        cuerpo = json.loads(request.body)
    except (ValueError, RecursionError):  # mal formado, no UTF-8 o demasiado anidado
        return _json({"error": "el cuerpo debe ser JSON"}, status=400)
    mensaje = cuerpo.get("mensaje") if isinstance(cuerpo, dict) else None
    if not isinstance(mensaje, str):
        return _json({"error": "mensaje es obligatorio y debe ser texto"}, status=400)
    if len(mensaje) > MAX_MENSAJE:
        return _json({"error": f"el mensaje no puede pasar de {MAX_MENSAJE} caracteres"}, status=400)

    try:
        asistente_ia = obtener_asistente()
    except FileNotFoundError:
        return _json({"error": "el asistente no está disponible: falta entrenar el modelo"}, status=503)
    return _json(asistente_ia.responder(mensaje, TiendaParaAsistente(), cuerpo.get("contexto")))
