from django.test import SimpleTestCase

from uniformes.asistente import (
    AYUDA,
    Asistente,
    ClasificadorIntenciones,
    Comprension,
    RecuperadorPorTemas,
    obtener_asistente,
)


class ClasificadorFalso:
    def __init__(self, intencion, confianza=0.9, dudosa=False):
        self.comprension = Comprension(intencion, confianza, dudosa)

    def comprender(self, texto):
        return self.comprension


class RecuperadorFalso:
    def __init__(self, trozo=None):
        self.trozo = trozo
        self.consultas = []

    def buscar(self, pregunta, intencion):
        self.consultas.append((pregunta, intencion))
        return self.trozo


TROZO = {"id": "cambios-01", "documento": "Política de cambios", "fecha": "2026-08-01",
         "texto": "Los cambios de talla se aceptan en 15 días."}

PRENDA = {"id": 10, "nombre": "Suéter", "descripcion": "", "nivel": "primaria", "precio_mxn": 270.0}

PEDIDO = {
    "folio": "A7E0E576", "estado": "registrado", "prenda": PRENDA, "talla": "14", "confianza": 0.0,
    "motivo": "el modelo prefería la talla 12 (94%), pero la talla 12 está agotada",
    "corregida_por_reglas": True,
    "alumno": {"estatura_cm": 138.0, "peso_kg": 34.0, "edad_anios": 9.5},
}


class TiendaFalsa:
    def __init__(self, pedidos=(), productos=(PRENDA,), resultado=None):
        self._pedidos = {p["folio"]: p for p in pedidos}
        self._productos = list(productos)
        self.resultado = resultado or {"talla": "14", "confianza": 0.0, "corregida": True, "motivo": "la 12 está agotada"}
        self.recomendaciones = []

    def pedido(self, folio):
        return self._pedidos.get(folio)

    def productos(self, prenda, nivel):
        return [p for p in self._productos if (not prenda or p["nombre"] == prenda) and (not nivel or p["nivel"] == nivel)]

    def existencias(self, prenda_id):
        return [{"talla": "12", "cantidad": 0}, {"talla": "14", "cantidad": 12}]

    def recomendar(self, prenda_id, alumno):
        self.recomendaciones.append((prenda_id, alumno))
        return self.resultado


def asistente(intencion="no_se", trozo=None, **clasificador):
    recuperador = RecuperadorFalso(trozo)
    return Asistente(ClasificadorFalso(intencion, **clasificador), recuperador), recuperador


class Conversacion(SimpleTestCase):
    def test_un_mensaje_vacio_pide_que_escriba_su_pregunta(self):
        respuesta = asistente()[0].responder("   ", TiendaFalsa())
        self.assertEqual(respuesta["intencion"], "no_se")
        self.assertIn("Escríbeme tu pregunta", respuesta["respuesta"])

    def test_saludo_y_despedida(self):
        saludo = asistente("saludo")[0].responder("hola", TiendaFalsa())
        self.assertEqual(saludo["intencion"], "saludo")
        self.assertIn(AYUDA, saludo["respuesta"])
        despedida = asistente("despedida")[0].responder("gracias", TiendaFalsa())
        self.assertEqual(despedida["intencion"], "despedida")

    def test_la_confianza_se_redondea(self):
        respuesta = asistente("saludo", confianza=0.912345)[0].responder("hola", TiendaFalsa())
        self.assertEqual(respuesta["confianza"], 0.9123)

    def test_fuera_de_dominio(self):
        respuesta = asistente("no_se", dudosa=False)[0].responder("capital de Francia", TiendaFalsa())
        self.assertIn("se sale de lo que puedo ayudarte", respuesta["respuesta"])

    def test_si_el_modelo_no_esta_seguro_lo_dice_en_vez_de_adivinar(self):
        respuesta = asistente("no_se", confianza=0.1, dudosa=True)[0].responder("asdf", TiendaFalsa())
        self.assertEqual(respuesta["intencion"], "no_se")
        self.assertIn("No estoy seguro de haber entendido", respuesta["respuesta"])


class Pedidos(SimpleTestCase):
    def test_rastreo_sin_folio_lo_pide(self):
        respuesta = asistente("rastreo_folio")[0].responder("donde esta mi pedido", TiendaFalsa())
        self.assertIn("Pásame tu folio", respuesta["respuesta"])

    def test_rastreo_con_un_folio_que_no_existe(self):
        respuesta = asistente("rastreo_folio")[0].responder("pedido 00000000", TiendaFalsa())
        self.assertIn("No encontré el folio 00000000", respuesta["respuesta"])

    def test_rastreo_con_un_folio_real_trae_el_pedido(self):
        respuesta = asistente("rastreo_folio")[0].responder("donde esta a7e0e576", TiendaFalsa([PEDIDO]))
        self.assertEqual(respuesta["folio"], "A7E0E576")
        self.assertEqual(respuesta["pedido"]["talla"], "14")
        self.assertIn("talla 14", respuesta["respuesta"])
        self.assertIn("Estado: registrado", respuesta["respuesta"])

    def test_explicar_una_talla_corregida_repite_el_motivo_guardado(self):
        # El asistente no recalcula: lee lo que el recomendador guardó en el pedido.
        respuesta = asistente("explicar_talla")[0].responder("por que A7E0E576", TiendaFalsa([PEDIDO]))
        self.assertIn(PEDIDO["motivo"], respuesta["respuesta"])
        self.assertIn("138 cm", respuesta["respuesta"])

    def test_explicar_una_talla_sin_correccion_cita_la_confianza(self):
        pedido = dict(PEDIDO, corregida_por_reglas=False, confianza=0.95, talla="12", motivo="árbol")
        respuesta = asistente("explicar_talla")[0].responder("por que A7E0E576", TiendaFalsa([pedido]))
        self.assertIn("95% de confianza", respuesta["respuesta"])
        self.assertIn("no la modificaron", respuesta["respuesta"])


class Catalogo(SimpleTestCase):
    def test_busca_la_prenda_y_el_nivel_que_menciona(self):
        tienda = TiendaFalsa()
        respuesta = asistente("buscar_producto")[0].responder("tienen suéter de primaria?", tienda)
        self.assertEqual([p["nombre"] for p in respuesta["productos"]], ["Suéter"])
        self.assertEqual(respuesta["accion"], "abrir_catalogo")

    def test_sin_resultados_sugiere_como_preguntar(self):
        respuesta = asistente("buscar_producto")[0].responder("tienen pants de primaria?", TiendaFalsa())
        self.assertNotIn("productos", respuesta)
        self.assertIn("No encontré prendas", respuesta["respuesta"])

    def test_una_busqueda_que_no_habla_del_catalogo_es_fuera_de_dominio(self):
        respuesta = asistente("buscar_producto")[0].responder("cuánto cuesta un vuelo a Cancún", TiendaFalsa())
        self.assertEqual(respuesta["intencion"], "no_se")
        self.assertNotIn("productos", respuesta)
        self.assertIn("Eso se sale", respuesta["respuesta"])

    def test_pedir_el_catalogo_sin_nombrar_prenda_si_lista_productos(self):
        respuesta = asistente("buscar_producto")[0].responder("muéstrame el catálogo", TiendaFalsa())
        self.assertEqual(respuesta["intencion"], "buscar_producto")
        self.assertIn("productos", respuesta)


class Documentos(SimpleTestCase):
    def test_una_pregunta_de_cambios_cita_el_documento_con_su_fuente(self):
        respuesta, recuperador = asistente("pregunta_cambios", trozo=TROZO)
        salida = respuesta.responder("puedo cambiar la talla", TiendaFalsa())
        self.assertIn("Los cambios de talla se aceptan en 15 días.", salida["respuesta"])
        self.assertIn("Fuente: Política de cambios, vigente desde 2026-08-01", salida["respuesta"])
        self.assertEqual(salida["fuentes"], ["cambios-01"])
        self.assertEqual(recuperador.consultas[0][1], "pregunta_cambios")

    def test_si_ningun_documento_contesta_no_inventa(self):
        salida = asistente("pregunta_cambios", trozo=None)[0].responder("puedo cambiar la talla", TiendaFalsa())
        self.assertIn("No tengo esa información", salida["respuesta"])
        self.assertNotIn("fuentes", salida)


class Tallas(SimpleTestCase):
    MENSAJE = "suéter de primaria, niña de 9.5 años, mide 138 cm y pesa 34 kg, con espacio para crecer"

    def test_con_todos_los_datos_consulta_al_recomendador(self):
        tienda = TiendaFalsa()
        respuesta = asistente("pedir_talla")[0].responder(self.MENSAJE, tienda)
        self.assertEqual(len(tienda.recomendaciones), 1)
        prenda_id, alumno = tienda.recomendaciones[0]
        self.assertEqual(prenda_id, 10)
        self.assertEqual(alumno, {
            "estatura_cm": 138.0, "peso_kg": 34.0, "edad_anios": 9.5, "genero": "nina",
            "ajuste": "normal", "crecimiento": 1,
        })
        self.assertEqual(respuesta["ficha"]["talla"], "14")  # la que dijo el recomendador
        self.assertIn("Talla sugerida por el recomendador: 14", respuesta["respuesta"])
        self.assertEqual(respuesta["contexto"]["nivel"], "primaria")

    def test_la_talla_sale_siempre_del_recomendador_no_del_asistente(self):
        tienda = TiendaFalsa(resultado={"talla": "99", "confianza": 0.5, "corregida": False, "motivo": ""})
        respuesta = asistente("pedir_talla")[0].responder(self.MENSAJE, tienda)
        self.assertEqual(respuesta["ficha"]["talla"], "99")

    def test_si_el_recomendador_rechaza_los_datos_lo_dice(self):
        tienda = TiendaFalsa(resultado={"error": "la edad 20 no corresponde a primaria"})
        respuesta = asistente("pedir_talla")[0].responder(self.MENSAJE, tienda)
        self.assertIn("El recomendador no pudo sugerir una talla: la edad 20", respuesta["respuesta"])
        self.assertNotIn("talla", respuesta["ficha"])

    def test_con_datos_incompletos_pide_lo_que_falta_y_no_consulta(self):
        tienda = TiendaFalsa()
        respuesta = asistente("pedir_talla")[0].responder("suéter de primaria, niña de 9 años", tienda)
        self.assertEqual(tienda.recomendaciones, [])
        self.assertIn("me falta: la estatura, el peso", respuesta["respuesta"])
        self.assertEqual(respuesta["contexto"]["edad_anios"], 9.0)

    def test_sin_dato_alguno_muestra_las_tallas_por_nivel(self):
        respuesta = asistente("pedir_talla")[0].responder("que talla le compro a mi hijo", TiendaFalsa())
        self.assertIn("Tallas por nivel", respuesta["respuesta"])

    def test_con_medidas_dice_lo_que_anoto_y_no_repite_la_tabla(self):
        contexto = {"genero": "nino"}
        respuesta = asistente("pedir_talla")[0].responder("mide 160cm y pesa 80 kilos", TiendaFalsa(), contexto)
        self.assertIn("Anoté: 160 cm, 80 kg.", respuesta["respuesta"])
        self.assertNotIn("Tallas por nivel", respuesta["respuesta"])

    def test_el_ejemplo_solo_pide_lo_que_falta(self):
        contexto = {"genero": "nino", "estatura_cm": 160, "peso_kg": 80}
        respuesta = asistente("pedir_talla")[0].responder("que talla le queda", TiendaFalsa(), contexto)
        self.assertIn("por ejemplo: «suéter de primaria, 9 años».", respuesta["respuesta"])

    def test_completa_los_datos_con_el_contexto_de_mensajes_anteriores(self):
        tienda = TiendaFalsa()
        contexto = {"prenda": "Suéter", "nivel": "primaria", "genero": "nina", "estatura_cm": 138, "edad_anios": 9.5}
        respuesta = asistente("pedir_talla")[0].responder("pesa 34 kg", tienda, contexto)
        self.assertEqual(len(tienda.recomendaciones), 1)
        self.assertEqual(respuesta["ficha"]["talla"], "14")

    def test_si_cambia_el_genero_se_olvidan_las_medidas_del_otro_alumno(self):
        tienda = TiendaFalsa()
        contexto = {"prenda": "Suéter", "nivel": "primaria", "genero": "nina", "estatura_cm": 138, "peso_kg": 34, "edad_anios": 9}
        respuesta = asistente("pedir_talla")[0].responder("ahora es para mi hijo, 120 cm", tienda, contexto)
        self.assertEqual(tienda.recomendaciones, [])
        self.assertEqual(respuesta["contexto"]["estatura_cm"], 120.0)
        self.assertNotIn("peso_kg", respuesta["contexto"])

    def test_con_un_folio_en_el_mensaje_no_se_toma_como_pregunta_de_talla(self):
        tienda = TiendaFalsa([PEDIDO])
        respuesta = asistente("pedir_talla")[0].responder(f"talla de {PEDIDO['folio']}, mide 138 cm y pesa 34 kg", tienda)
        self.assertEqual(tienda.recomendaciones, [])
        self.assertNotEqual(respuesta["intencion"], "pedir_talla")

    def test_un_contexto_manipulado_se_ignora(self):
        tienda = TiendaFalsa()
        contexto = {"estatura_cm": 10**9, "nivel": "doctorado", "admin": True}
        respuesta = asistente("pedir_talla")[0].responder("que talla compro", tienda, contexto)
        self.assertEqual(tienda.recomendaciones, [])
        self.assertNotIn("admin", respuesta["contexto"])
        self.assertNotIn("estatura_cm", respuesta["contexto"])


class ModeloEntrenado(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.clasificador = ClasificadorIntenciones()

    def intencion(self, frase):
        return self.clasificador.comprender(frase).intencion

    def test_reconoce_las_intenciones_principales(self):
        esperadas = {
            "hola, buenas tardes": "saludo",
            "gracias, hasta luego": "despedida",
            "donde esta mi pedido A7E0E576": "rastreo_folio",
            "por que me salio esa talla en el pedido A7E0E576": "explicar_talla",
            "que talla le compro a mi hijo": "pedir_talla",
            "tienen playeras polo": "buscar_producto",
            "puedo cambiar la talla": "pregunta_cambios",
        }
        for frase, intencion in esperadas.items():
            with self.subTest(frase=frase):
                self.assertEqual(self.intencion(frase), intencion)

    def test_lo_que_no_es_de_uniformes_cae_en_no_se(self):
        self.assertEqual(self.intencion("cual es la capital de Francia"), "no_se")

    def test_el_folio_no_cambia_la_intencion(self):
        self.assertEqual(self.intencion("donde esta mi pedido A7E0E576"), self.intencion("donde esta mi pedido 1B2C3D4E"))

    def test_con_un_umbral_imposible_siempre_duda(self):
        exigente = ClasificadorIntenciones(umbral=1.01)
        comprension = exigente.comprender("hola, buenas tardes")
        self.assertTrue(comprension.dudosa)
        self.assertEqual(comprension.intencion, "no_se")

    def test_la_confianza_es_una_probabilidad(self):
        self.assertTrue(0 <= self.clasificador.comprender("hola").confianza <= 1)

    def test_los_corpus_citan_un_documento_de_la_intencion_pedida(self):
        recuperador = RecuperadorPorTemas()
        trozo = recuperador.buscar("puedo cambiar la talla", "pregunta_cambios")
        self.assertEqual(trozo["intencion"], "pregunta_cambios")
        self.assertTrue(trozo["fecha"] and trozo["documento"])

    def test_una_intencion_sin_corpus_no_devuelve_nada(self):
        self.assertIsNone(RecuperadorPorTemas().buscar("hola", "saludo"))

    def test_el_asistente_se_carga_una_sola_vez(self):
        self.assertIs(obtener_asistente(), obtener_asistente())
