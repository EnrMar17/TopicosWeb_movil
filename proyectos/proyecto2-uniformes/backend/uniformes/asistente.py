import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .datos_talla import MEDIDAS, buscar_nivel, buscar_prenda, extraer, limpiar_contexto
from .reglas import TALLAS_POR_NIVEL
from .texto import UMBRAL_CONFIANZA, normalizar, sacar_folio, sin_acentos

RUTA_MODELO = Path(__file__).resolve().parent / "modelo" / "modelo_asistente.joblib"
CARPETA_CORPUS = Path(__file__).resolve().parent / "corpus"

# Qué corpus (archivo .json) consulta cada intención.
CORPUS_POR_INTENCION = {
    "pedir_talla": "tallas",
    "pregunta_cambios": "cambios",
}
# Intenciones que se contestan solo citando un documento.
INTENCIONES_CORPUS = set(CORPUS_POR_INTENCION) - {"pedir_talla"}
# Palabras que muestran que se pregunta por el catálogo aunque no se nombre una prenda o un nivel.
PALABRAS_CATALOGO = ("uniform", "prenda", "product", "catalog", "pieza", "ropa", "deport")

LIMITE_PRODUCTOS = 6

PALABRAS_VACIAS = {
    "a", "al", "ante", "con", "cual", "cuales", "cuanto", "cuantos", "de", "del", "el", "en", "es",
    "esta", "hay", "la", "las", "le", "lo", "los", "me", "mi", "mis", "no", "o", "para", "por", "que",
    "se", "si", "su", "talla", "tallas", "tiene", "tienen", "un", "una", "y", "yo", "puedo", "puede", "quiero",
}

AYUDA = (
    "Puedo ayudarte a saber qué talla comprar, revisar tu pedido con su folio (y explicarte su talla), "
    "buscar prendas y resolver dudas sobre cambios de talla."
)


@dataclass(frozen=True)
class Comprension:
    intencion: str
    confianza: float
    dudosa: bool  # el modelo no estaba seguro (por debajo del umbral)


class ClasificadorIntenciones:
    def __init__(self, ruta=RUTA_MODELO, umbral=UMBRAL_CONFIANZA):
        self._modelo = joblib.load(ruta)
        self._umbral = umbral

    def comprender(self, texto):
        probabilidades = self._modelo.predict_proba([normalizar(texto)])[0]
        mejor = probabilidades.argmax()
        confianza = float(probabilidades[mejor])
        if confianza < self._umbral:
            return Comprension("no_se", confianza, dudosa=True)
        return Comprension(str(self._modelo.classes_[mejor]), confianza, dudosa=False)


class RecuperadorCorpus:
    def __init__(self, ruta):
        self._trozos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        self._vectorizador = TfidfVectorizer(
            strip_accents="unicode", ngram_range=(1, 2), stop_words=sorted(PALABRAS_VACIAS)
        )
        self._matriz = self._vectorizador.fit_transform(
            [f"{t['documento']} {t['texto']}" for t in self._trozos]
        )

    def buscar(self, pregunta, intencion):
        candidatos = [i for i, t in enumerate(self._trozos) if t["intencion"] == intencion]
        if not candidatos:
            return None
        similitud = cosine_similarity(self._vectorizador.transform([pregunta]), self._matriz[candidatos])[0]
        mejor = similitud.argmax()
        if similitud[mejor] <= 0:
            return None
        return self._trozos[candidatos[mejor]]


class RecuperadorPorTemas:
    def __init__(self, carpeta=CARPETA_CORPUS):
        self._corpus = {
            nombre: RecuperadorCorpus(Path(carpeta) / f"{nombre}.json")
            for nombre in set(CORPUS_POR_INTENCION.values())
        }

    def buscar(self, pregunta, intencion):
        nombre = CORPUS_POR_INTENCION.get(intencion)
        if nombre is None:
            return None
        return self._corpus[nombre].buscar(pregunta, intencion)


def _anotados(nuevos):
    partes = []
    if "prenda" in nuevos:
        partes.append(nuevos["prenda"].lower())
    if "nivel" in nuevos:
        partes.append(nuevos["nivel"])
    if "genero" in nuevos:
        partes.append("niño" if nuevos["genero"] == "nino" else "niña")
    if "edad_anios" in nuevos:
        partes.append(f"{nuevos['edad_anios']:g} años")
    if "estatura_cm" in nuevos:
        partes.append(f"{nuevos['estatura_cm']:g} cm")
    if "peso_kg" in nuevos:
        partes.append(f"{nuevos['peso_kg']:g} kg")
    if "ajuste" in nuevos:
        partes.append(f"ajuste {nuevos['ajuste']}")
    if "crecimiento" in nuevos:
        partes.append("con espacio para crecer" if nuevos["crecimiento"] else "sin espacio para crecer")
    return ", ".join(partes)


def _ejemplo(datos):
    prenda = "" if "prenda" in datos else "suéter"
    nivel = "" if "nivel" in datos else "de primaria"
    genero = "" if "genero" in datos else "niña"
    edad = "" if "edad_anios" in datos else "9 años"
    estatura = "" if "estatura_cm" in datos else "mide 138 cm"
    peso = "" if "peso_kg" in datos else "pesa 34 kg"
    alumno = " de ".join(p for p in (genero, edad) if p)
    medidas = " y ".join(p for p in (estatura, peso) if p)
    return ", ".join(p for p in (" ".join(p for p in (prenda, nivel) if p), alumno, medidas) if p)


def _cita(trozo):
    return f"{trozo['texto']} (Fuente: {trozo['documento']}, vigente desde {trozo['fecha']}.)"


class Asistente:
    def __init__(self, clasificador, recuperador):
        self._clasificador = clasificador
        self._recuperador = recuperador

    def responder(self, texto, tienda, contexto=None):
        texto = (texto or "").strip()
        if not texto:
            return self._salida("no_se", 0.0, "Escríbeme tu pregunta. " + AYUDA)

        comprension = self._clasificador.comprender(texto)
        folio = sacar_folio(texto)
        intencion = comprension.intencion

        previos = limpiar_contexto(contexto)
        nuevos = extraer(texto)
        if not folio and self._habla_de_talla(intencion, texto, previos, nuevos):
            return self._talla(comprension, texto, previos, nuevos, tienda)

        if intencion == "saludo":
            return self._salida(intencion, comprension, "¡Hola! Soy el asistente de uniformes escolares. " + AYUDA)

        if intencion == "despedida":
            return self._salida(intencion, comprension, "¡Con gusto! Si necesitas algo más, aquí estoy.")

        if intencion in ("rastreo_folio", "explicar_talla"):
            return self._sobre_pedido(intencion, comprension, folio, tienda.pedido)

        # Si no menciona prendas, nivel ni el catálogo («cuánto cuesta un vuelo»), es fuera de dominio.
        if intencion == "buscar_producto" and _habla_del_catalogo(texto):
            return self._productos(comprension, texto, tienda.productos)

        if intencion in INTENCIONES_CORPUS:
            trozo = self._recuperador.buscar(texto, intencion)
            if trozo is None:
                return self._salida(
                    intencion, comprension,
                    "No tengo esa información a la mano. Pregúntalo en tienda, de lunes a sábado de 9:00 a 18:00.",
                )
            return self._salida(intencion, comprension, _cita(trozo), fuentes=[trozo["id"]])

        # Fuera de dominio o el modelo no estuvo seguro.
        inicio = "No estoy seguro de haber entendido tu pregunta. " if comprension.dudosa else (
            "Eso se sale de lo que puedo ayudarte. "
        )
        return self._salida(
            "no_se", comprension,
            inicio + AYUDA + " Si prefieres atención en persona, visita la tienda de lunes a sábado de 9:00 a 18:00.",
        )

    # ---- tallas: corpus de tallas + datos vivos + recomendador ---------------------------

    @staticmethod
    def _habla_de_talla(intencion, texto, previos, nuevos):
        medidas = sum(clave in nuevos for clave in MEDIDAS)
        if intencion == "pedir_talla" or medidas >= 2:
            return True
        # Continuación: ya se estaba calculando una talla y llega un dato más.
        if not previos or not nuevos:
            return False
        if medidas:
            return True
        # Una respuesta corta: «es un suéter de primaria», «con espacio para crecer».
        aporta = any(clave not in previos for clave in nuevos)
        corta = len(texto.split()) <= 5 and intencion not in INTENCIONES_CORPUS
        return corta and (aporta or intencion == "no_se")

    def _talla(self, comprension, texto, previos, nuevos, tienda):
        datos = {**previos, **nuevos}
        # Si ahora se habla de otro alumno, sus medidas anteriores ya no sirven.
        if "genero" in previos and datos["genero"] != previos["genero"]:
            datos = {k: v for k, v in datos.items() if k not in MEDIDAS or k in nuevos}

        partes, fuentes, ficha = [], [], None
        prenda = self._buscar_prenda_en_catalogo(datos, tienda)
        if prenda:
            # Precio y existencias van aparte para la tarjeta.
            ficha = {
                "prenda_id": prenda["id"], "prenda": prenda["nombre"], "nivel": prenda["nivel"],
                "precio_mxn": prenda["precio_mxn"], "existencias": tienda.existencias(prenda["id"]),
            }
        elif "prenda" in datos and "nivel" in datos:
            niveles = ", ".join(
                p["nivel"] for p in tienda.productos(datos["prenda"], "") if p["nombre"] == datos["prenda"]
            )
            partes.append(f"No hay {datos['prenda']} para {datos['nivel']}; se vende para: {niveles}.")
        elif "nivel" in datos:
            tallas = ", ".join(TALLAS_POR_NIVEL[datos["nivel"]])
            partes.append(f"En {datos['nivel']} las tallas son {tallas}.")

        nombres = {
            "prenda": "la prenda", "nivel": "el nivel escolar", "genero": "si es niño o niña",
            "estatura_cm": "la estatura", "peso_kg": "el peso", "edad_anios": "la edad",
        }
        faltan = [descripcion for campo, descripcion in nombres.items() if campo not in datos]

        if prenda and not faltan:
            texto_talla, resultado = self._sugerencia(prenda, datos, tienda)
            partes.append(texto_talla)
            ficha.update(resultado)
        else:
            anotados = _anotados(nuevos)
            if anotados:
                partes.insert(0, "Anoté: " + anotados + ".")
            if not any(clave in datos for clave in MEDIDAS):
                # La guía y la tabla de tallas solo mientras todavía no hay medidas.
                guia = self._recuperador.buscar(texto, "pedir_talla") or self._recuperador.buscar(
                    "medidas estatura peso edad", "pedir_talla"
                )
                if guia:
                    partes.append(_cita(guia))
                    fuentes.append(guia["id"])
                if "nivel" not in datos:
                    partes.append("Tallas por nivel: " + "; ".join(
                        f"{nivel}: {', '.join(tallas)}" for nivel, tallas in TALLAS_POR_NIVEL.items()
                    ) + ".")
            if faltan:
                partes.append(
                    "Para decirte la talla me falta: " + ", ".join(faltan) + ". Escríbelo aquí, por ejemplo: "
                    f"«{_ejemplo(datos)}»."
                )
        return self._salida(
            "pedir_talla", comprension, "\n\n".join(partes),
            contexto=datos, ficha=ficha, fuentes=fuentes or None, accion="abrir_catalogo",
        )

    @staticmethod
    def _buscar_prenda_en_catalogo(datos, tienda):
        if "prenda" not in datos or "nivel" not in datos:
            return None
        encontradas = tienda.productos(datos["prenda"], datos["nivel"])
        return next((p for p in encontradas if p["nombre"] == datos["prenda"]), None)

    @staticmethod
    def _sugerencia(prenda, datos, tienda):
        alumno = {clave: datos[clave] for clave in MEDIDAS + ("genero",)}
        alumno["ajuste"] = datos.get("ajuste", "normal")
        alumno["crecimiento"] = datos.get("crecimiento", 0)
        resultado = tienda.recomendar(prenda["id"], alumno)
        if "error" in resultado:
            return f"El recomendador no pudo sugerir una talla: {resultado['error']}.", {}
        if resultado["corregida"]:
            motivo = resultado["motivo"]
            motivo = f"{motivo[0].upper()}{motivo[1:]}."
        else:
            motivo = f"Es la que mejor le queda según el modelo ({resultado['confianza']:.0%} de confianza)."
        espacio = "con" if alumno["crecimiento"] else "sin"
        usados = (
            f"{alumno['estatura_cm']:g} cm, {alumno['peso_kg']:g} kg, {alumno['edad_anios']:g} años, "
            f"ajuste {alumno['ajuste']} y {espacio} espacio para crecer"
        )
        texto = (
            f"Talla sugerida por el recomendador: {resultado['talla']}. Si algo cambia, dímelo. "
            "Es solo una consulta: para tener folio, regístrala desde la prenda."
        )
        return texto, {"talla": resultado["talla"], "motivo": motivo, "datos": usados}

    # ---- respuestas que usan datos vivos -------------------------------------------------

    def _sobre_pedido(self, intencion, comprension, folio, buscar_pedido):
        if not folio:
            return self._salida(
                intencion, comprension,
                "Pásame tu folio (8 caracteres, por ejemplo 1A2B3C4D) y reviso tu pedido.",
            )
        pedido = buscar_pedido(folio)
        if pedido is None:
            return self._salida(
                intencion, comprension,
                f"No encontré el folio {folio} en el sistema. Revisa que esté bien escrito.", folio=folio,
            )
        prenda = pedido["prenda"]
        if intencion == "rastreo_folio":
            respuesta = (
                f"Tu pedido {folio}: {prenda['nombre']} de {prenda['nivel']}, talla {pedido['talla']}. "
                f"Estado: {pedido['estado']}."
            )
        else:
            respuesta = self._explicar(pedido, folio)
        return self._salida(intencion, comprension, respuesta, folio=folio, pedido=pedido)

    @staticmethod
    def _explicar(pedido, folio):
        a = pedido["alumno"]
        prenda = pedido["prenda"]
        datos = f"Con estatura {a['estatura_cm']:g} cm, peso {a['peso_kg']:g} kg y {a['edad_anios']:g} años"
        if pedido["corregida_por_reglas"]:
            # Se usa el motivo guardado en el pedido.
            return (
                f"{datos}, para tu pedido {folio} ({prenda['nombre']}, {prenda['nivel']}) "
                f"{pedido['motivo']}."
            )
        return (
            f"{datos}, el modelo calculó que la talla {pedido['talla']} es la que mejor le queda a tu pedido "
            f"{folio} ({prenda['nombre']}, {prenda['nivel']}), con {pedido['confianza']:.0%} de confianza. "
            "Las reglas de la tienda no la modificaron."
        )

    def _productos(self, comprension, texto, buscar_productos):
        prenda = buscar_prenda(texto) or ""
        nivel = buscar_nivel(texto) or ""
        productos = buscar_productos(prenda, nivel)
        if not productos:
            return self._salida(
                "buscar_producto", comprension,
                "No encontré prendas con esa descripción. Prueba con «suéter de primaria» o «pants».",
                accion="abrir_catalogo",
            )
        return self._salida(
            "buscar_producto", comprension, "Esto es lo que encontré:",
            productos=productos, accion="abrir_catalogo",
        )

    @staticmethod
    def _salida(intencion, comprension, respuesta, **extra):
        confianza = comprension if isinstance(comprension, float) else comprension.confianza
        salida = {"intencion": intencion, "confianza": round(confianza, 4), "respuesta": respuesta}
        salida.update({k: v for k, v in extra.items() if v is not None})
        return salida


def _habla_del_catalogo(texto):
    plano = sin_acentos(texto)
    return bool(buscar_prenda(texto) or buscar_nivel(texto) or any(p in plano for p in PALABRAS_CATALOGO))


@lru_cache(maxsize=1)
def obtener_asistente():
    return Asistente(ClasificadorIntenciones(), RecuperadorPorTemas())
