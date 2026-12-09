from django.test import SimpleTestCase

from uniformes import datos_talla, texto


class Texto(SimpleTestCase):
    def test_sin_acentos_ni_mayusculas(self):
        self.assertEqual(texto.sin_acentos("Niña de SUÉTER"), "nina de sueter")
        self.assertEqual(texto.sin_acentos(None), "")

    def test_encuentra_un_folio_y_lo_pasa_a_mayusculas(self):
        self.assertEqual(texto.sacar_folio("mi pedido es a7e0e576, gracias"), "A7E0E576")
        self.assertEqual(texto.sacar_folio("A7E0E576"), "A7E0E576")

    def test_sin_folio(self):
        for frase in ("hola", "", None, "talla 14", "A7E0E57", "A7E0E5761"):
            with self.subTest(frase=frase):
                self.assertIsNone(texto.sacar_folio(frase))

    def test_una_palabra_de_ocho_letras_no_se_confunde_con_un_folio(self):
        # Un folio tiene al menos un dígito: «deadbeef» es solo una palabra.
        self.assertIsNone(texto.sacar_folio("deadbeef"))

    def test_normalizar_cambia_el_folio_por_la_palabra_folio(self):
        self.assertEqual(texto.normalizar("¿cómo va A7E0E576?").split(), ["¿cómo", "va", "folio", "?"])
        self.assertEqual(texto.normalizar("  hola  "), "hola")
        self.assertEqual(texto.normalizar(None), "")


class LecturaDeDatos(SimpleTestCase):
    def test_lee_todos_los_datos_de_una_frase_completa(self):
        datos = datos_talla.extraer("suéter de primaria, niña de 9 años, mide 138 cm y pesa 34 kg")
        self.assertEqual(datos, {
            "prenda": "Suéter", "nivel": "primaria", "estatura_cm": 138.0, "peso_kg": 34.0,
            "edad_anios": 9.0, "genero": "nina",
        })

    def test_no_inventa_datos_que_no_se_mencionan(self):
        self.assertEqual(datos_talla.extraer("hola, buenas tardes"), {})
        self.assertEqual(datos_talla.extraer(""), {})
        self.assertEqual(datos_talla.extraer(None), {})

    def test_la_estatura_en_metros_se_pasa_a_centimetros(self):
        self.assertEqual(datos_talla.extraer("mide 1.38 m")["estatura_cm"], 138.0)
        self.assertEqual(datos_talla.extraer("mide 1,45")["estatura_cm"], 145.0)

    def test_acepta_coma_decimal_en_el_peso(self):
        self.assertEqual(datos_talla.extraer("pesa 34,5 kilos")["peso_kg"], 34.5)

    def test_las_palabras_del_genero(self):
        self.assertEqual(datos_talla.extraer("es para mi hijo")["genero"], "nino")
        self.assertEqual(datos_talla.extraer("es para mi sobrina")["genero"], "nina")

    def test_ajuste(self):
        self.assertEqual(datos_talla.extraer("lo quiero holgado")["ajuste"], "holgado")
        self.assertEqual(datos_talla.extraer("ajustado por favor")["ajuste"], "ajustado")
        self.assertEqual(datos_talla.extraer("ajuste normal")["ajuste"], "normal")

    def test_espacio_para_crecer(self):
        self.assertEqual(datos_talla.extraer("con espacio para que crezca")["crecimiento"], 1)
        self.assertEqual(datos_talla.extraer("sin espacio para crecer")["crecimiento"], 0)

    def test_prendas_y_niveles_sin_importar_acentos_ni_mayusculas(self):
        self.assertEqual(datos_talla.buscar_prenda("PANTALÓN"), "Pantalón")
        self.assertEqual(datos_talla.buscar_prenda("unos pants"), "Pants deportivo")
        self.assertIsNone(datos_talla.buscar_prenda("zapatos"))
        self.assertEqual(datos_talla.buscar_nivel("va en kinder"), "preescolar")
        self.assertEqual(datos_talla.buscar_nivel("Prepa"), "preparatoria")
        self.assertIsNone(datos_talla.buscar_nivel("universidad"))


class ContextoQueRegresaElCliente(SimpleTestCase):
    def test_conserva_lo_valido(self):
        contexto = {"prenda": "Suéter", "nivel": "primaria", "genero": "nina", "estatura_cm": 138, "crecimiento": 1}
        self.assertEqual(datos_talla.limpiar_contexto(contexto), contexto)

    def test_quita_claves_desconocidas(self):
        self.assertEqual(datos_talla.limpiar_contexto({"admin": True, "nivel": "primaria"}), {"nivel": "primaria"})

    def test_quita_valores_que_no_estan_permitidos(self):
        sucio = {"prenda": "Zapatos", "nivel": ["primaria"], "genero": "otro", "ajuste": 5}
        self.assertEqual(datos_talla.limpiar_contexto(sucio), {})

    def test_quita_numeros_absurdos(self):
        sucio = {"estatura_cm": 10**9, "peso_kg": float("nan"), "edad_anios": float("inf"), "crecimiento": "1"}
        self.assertEqual(datos_talla.limpiar_contexto(sucio), {})

    def test_cualquier_cosa_que_no_sea_un_diccionario_es_un_contexto_vacio(self):
        for valor in (None, "texto", [1, 2], 5):
            with self.subTest(valor=valor):
                self.assertEqual(datos_talla.limpiar_contexto(valor), {})
