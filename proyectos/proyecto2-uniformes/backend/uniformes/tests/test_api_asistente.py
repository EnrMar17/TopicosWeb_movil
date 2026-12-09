import io
import json

from django.core.management import call_command
from django.test import TestCase

from uniformes.models import Pedido, Prenda

MENSAJE_TALLA = "suéter de primaria, niña de 9.5 años, mide 138 cm y pesa 34 kg, con espacio para crecer"


class ChatDelComprador(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_catalogo", stdout=io.StringIO())
        cls.sueter = Prenda.objects.get(nombre="Suéter", nivel="primaria")  # su talla 12 está agotada

    def preguntar(self, mensaje, contexto=None):
        datos = {"mensaje": mensaje}
        if contexto is not None:
            datos["contexto"] = contexto
        return self.client.post("/uniformes/asistente/", json.dumps(datos), content_type="application/json")

    def registrar_pedido(self):
        cuerpo = {"prenda_id": self.sueter.id, "estatura_cm": 138, "peso_kg": 34, "edad_anios": 9.5,
                  "genero": "nina", "ajuste": "normal", "crecimiento": 1}
        return self.client.post("/uniformes/pedidos/", json.dumps(cuerpo), content_type="application/json").json()

    def test_saludo(self):
        respuesta = self.preguntar("hola, buenas tardes")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["intencion"], "saludo")
        self.assertEqual(set(datos) & {"intencion", "confianza", "respuesta"}, {"intencion", "confianza", "respuesta"})

    def test_fuera_de_dominio(self):
        datos = self.preguntar("cual es la capital de Francia").json()
        self.assertEqual(datos["intencion"], "no_se")
        self.assertIn("talla", datos["respuesta"])

    def test_consulta_de_un_pedido_real_por_su_folio(self):
        pedido = self.registrar_pedido()
        datos = self.preguntar(f"donde esta mi pedido {pedido['folio']}").json()
        self.assertEqual(datos["intencion"], "rastreo_folio")
        self.assertEqual(datos["folio"], pedido["folio"])
        self.assertEqual(datos["pedido"], pedido)
        self.assertIn("talla 14", datos["respuesta"])

    def test_el_folio_puede_escribirse_en_minusculas(self):
        pedido = self.registrar_pedido()
        datos = self.preguntar(f"donde esta mi pedido {pedido['folio'].lower()}").json()
        self.assertEqual(datos["folio"], pedido["folio"])

    def test_un_folio_que_no_existe(self):
        datos = self.preguntar("donde esta mi pedido 00000000").json()
        self.assertIn("No encontré el folio 00000000", datos["respuesta"])
        self.assertNotIn("pedido", datos)

    def test_explica_por_que_salio_una_talla_con_lo_que_se_guardo(self):
        pedido = self.registrar_pedido()
        datos = self.preguntar(f"por que me salio esa talla en el pedido {pedido['folio']}").json()
        self.assertEqual(datos["intencion"], "explicar_talla")
        self.assertIn("la talla 12 está agotada", datos["respuesta"])

    def test_busqueda_de_prendas(self):
        datos = self.preguntar("tienen suéter de primaria").json()
        self.assertEqual(datos["intencion"], "buscar_producto")
        self.assertEqual([p["nombre"] for p in datos["productos"]], ["Suéter"])

    def test_pregunta_de_cambios_cita_un_documento(self):
        datos = self.preguntar("puedo cambiar la talla").json()
        self.assertEqual(datos["intencion"], "pregunta_cambios")
        self.assertIn("Fuente:", datos["respuesta"])
        self.assertTrue(datos["fuentes"])

    def test_pide_la_talla_y_el_recomendador_corrige_a_la_14(self):
        datos = self.preguntar(MENSAJE_TALLA).json()
        self.assertEqual(datos["intencion"], "pedir_talla")
        self.assertEqual(datos["ficha"]["talla"], "14")
        self.assertEqual(datos["ficha"]["prenda_id"], self.sueter.id)
        self.assertIn("la talla 12 está agotada", datos["ficha"]["motivo"])

    def test_consultar_una_talla_no_registra_pedidos(self):
        antes = Pedido.objects.count()
        self.preguntar(MENSAJE_TALLA)
        self.assertEqual(Pedido.objects.count(), antes)

    def test_la_conversacion_se_completa_con_el_contexto(self):
        primero = self.preguntar("suéter de primaria, niña de 9.5 años, mide 138 cm").json()
        self.assertNotIn("talla", primero.get("ficha", {}))
        self.assertIn("me falta: el peso", primero["respuesta"])
        segundo = self.preguntar("pesa 34 kg y que crezca", primero["contexto"]).json()
        self.assertEqual(segundo["ficha"]["talla"], "14")

    def test_datos_que_el_recomendador_rechaza_se_explican(self):
        datos = self.preguntar("suéter de primaria, niña de 20 años, mide 138 cm y pesa 34 kg").json()
        self.assertIn("El recomendador no pudo sugerir una talla", datos["respuesta"])

    def test_un_contexto_manipulado_no_rompe_la_respuesta(self):
        for contexto in ({"estatura_cm": 10**30, "nivel": {"a": 1}}, "texto", [1, 2], {"peso_kg": "mucho"}):
            with self.subTest(contexto=contexto):
                self.assertEqual(self.preguntar("hola", contexto).status_code, 200)


class MensajesInvalidos(TestCase):
    def post(self, cuerpo):
        return self.client.post("/uniformes/asistente/", cuerpo, content_type="application/json")

    def assert_400(self, respuesta, contiene):
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn(contiene, respuesta.json()["error"])

    def test_json_mal_formado(self):
        self.assert_400(self.post("{no es json"), "el cuerpo debe ser JSON")

    def test_cuerpo_que_no_esta_en_utf8(self):
        self.assert_400(self.post(b"\xff\xfe"), "el cuerpo debe ser JSON")

    def test_json_demasiado_anidado(self):
        self.assert_400(self.post("[" * 100_000), "el cuerpo debe ser JSON")

    def test_el_mensaje_es_obligatorio_y_debe_ser_texto(self):
        for cuerpo in ({}, {"mensaje": 5}, {"mensaje": None}, {"mensaje": ["hola"]}, [1, 2], "hola"):
            with self.subTest(cuerpo=cuerpo):
                self.assert_400(self.post(json.dumps(cuerpo)), "mensaje es obligatorio")

    def test_limite_de_500_caracteres(self):
        self.assertEqual(self.post(json.dumps({"mensaje": "a" * 500})).status_code, 200)
        self.assert_400(self.post(json.dumps({"mensaje": "a" * 501})), "no puede pasar de 500")

    def test_un_mensaje_vacio_no_falla(self):
        respuesta = self.post(json.dumps({"mensaje": ""}))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Escríbeme tu pregunta", respuesta.json()["respuesta"])

    def test_solo_acepta_post(self):
        respuesta = self.client.get("/uniformes/asistente/")
        self.assertEqual(respuesta.status_code, 405)
