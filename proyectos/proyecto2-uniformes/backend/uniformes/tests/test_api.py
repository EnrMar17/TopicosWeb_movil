import io
import json

from django.core.management import call_command
from django.test import TestCase

from uniformes.models import Existencia, Pedido, Prenda


def cuerpo_valido(prenda_id, **cambios):
    datos = {
        "prenda_id": prenda_id, "nombre_alumno": "Ana", "estatura_cm": 138, "peso_kg": 34,
        "edad_anios": 9.5, "genero": "nina", "ajuste": "normal", "crecimiento": 1,
    }
    datos.update(cambios)
    return datos


class BaseApi(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("cargar_catalogo", stdout=io.StringIO())
        cls.sueter = Prenda.objects.get(nombre="Suéter", nivel="primaria")  # su talla 12 está agotada
        cls.polo = Prenda.objects.get(nombre="Playera polo", nivel="secundaria")

    ruta = "recomendar"

    def post(self, datos, ruta=None, **extra):
        return self.client.post(
            f"/uniformes/{ruta or self.ruta}/", json.dumps(datos), content_type="application/json", **extra
        )

    def post_crudo(self, cuerpo, ruta=None):
        return self.client.post(f"/uniformes/{ruta or self.ruta}/", cuerpo, content_type="application/json")

    def registrar(self, datos):
        return self.post(datos, ruta="pedidos")


class Estado(BaseApi):
    def test_estado(self):
        respuesta = self.client.get("/uniformes/estado/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["servicio"], "uniformes")


class Catalogo(BaseApi):
    def test_lista_las_prendas_con_sus_campos(self):
        prendas = self.client.get("/uniformes/catalogo/").json()["prendas"]
        self.assertEqual(len(prendas), Prenda.objects.count())
        self.assertEqual(set(prendas[0]), {"id", "nombre", "descripcion", "nivel", "precio_mxn"})

    def test_filtra_por_nivel(self):
        prendas = self.client.get("/uniformes/catalogo/?nivel=secundaria").json()["prendas"]
        self.assertTrue(prendas)
        self.assertEqual({p["nivel"] for p in prendas}, {"secundaria"})

    def test_busca_sin_importar_acentos_ni_mayusculas(self):
        for texto in ("sueter", "SUÉTER", "Suéter"):
            with self.subTest(texto=texto):
                nombres = {p["nombre"] for p in self.client.get("/uniformes/catalogo/", {"q": texto}).json()["prendas"]}
                self.assertEqual(nombres, {"Suéter"})

    def test_busqueda_sin_resultados(self):
        self.assertEqual(self.client.get("/uniformes/catalogo/?q=zzzz").json(), {"prendas": []})

    def test_detalle_con_existencias_y_talla_agotada(self):
        datos = self.client.get(f"/uniformes/catalogo/{self.sueter.id}/").json()
        existencias = {e["talla"]: e["cantidad"] for e in datos["existencias"]}
        self.assertEqual(existencias["12"], 0)
        self.assertGreater(existencias["10"], 0)

    def test_detalle_de_una_prenda_que_no_existe(self):
        respuesta = self.client.get("/uniformes/catalogo/999999/")
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.json(), {"error": "prenda no encontrada"})

    def test_solo_acepta_get(self):
        self.assertEqual(self.client.post("/uniformes/catalogo/").status_code, 405)


class Recomendar(BaseApi):
    def test_caso_en_que_las_reglas_corrigen_al_modelo(self):
        respuesta = self.post(cuerpo_valido(self.sueter.id))
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["preferida_por_modelo"], "12")
        self.assertEqual(datos["talla"], "14")
        self.assertTrue(datos["corregida_por_reglas"])
        self.assertIn("agotada", datos["motivo"])
        self.assertEqual(datos["descartadas"][0]["talla"], "12")
        self.assertEqual(datos["prenda"]["id"], self.sueter.id)

    def test_no_registra_pedido_ni_da_folio_aunque_se_consulte_varias_veces(self):
        antes = Pedido.objects.count()
        for _ in range(3):
            respuesta = self.post(cuerpo_valido(self.sueter.id))
            self.assertEqual(respuesta.status_code, 200)
            for campo in ("folio", "estado", "creado_en"):
                self.assertNotIn(campo, respuesta.json())
        self.assertEqual(Pedido.objects.count(), antes)

    def test_el_nivel_se_toma_de_la_prenda(self):
        datos = self.post(cuerpo_valido(self.polo.id, edad_anios=13, estatura_cm=155, peso_kg=45)).json()
        self.assertEqual(datos["alumno"]["nivel"], "secundaria")

    def test_edad_que_no_corresponde_al_nivel_da_422(self):
        respuesta = self.post(cuerpo_valido(self.sueter.id, edad_anios=20))
        self.assertEqual(respuesta.status_code, 422)
        self.assertIn("no corresponde a primaria", respuesta.json()["error"])

    def test_la_edad_maxima_de_la_api_sigue_siendo_25(self):
        respuesta = self.post(cuerpo_valido(self.polo.id, edad_anios=26, estatura_cm=165, peso_kg=55))
        self.assertEqual(respuesta.status_code, 400)

    def test_un_nino_de_preescolar_muy_alto_se_manda_a_la_tienda_no_a_otro_nivel(self):
        preescolar = Prenda.objects.get(nombre="Playera polo", nivel="preescolar")
        respuesta = self.post(cuerpo_valido(
            preescolar.id, genero="nino", edad_anios=6, estatura_cm=135, peso_kg=30, crecimiento=0))
        self.assertEqual(respuesta.status_code, 409)
        error = respuesta.json()["error"]
        self.assertIn("consulta en tienda", error)
        self.assertNotIn("busca la prenda en", error)

    def test_sin_talla_cercana_disponible_da_409(self):
        Existencia.objects.filter(prenda=self.sueter).update(cantidad=0)
        respuesta = self.post(cuerpo_valido(self.sueter.id))
        self.assertEqual(respuesta.status_code, 409)
        self.assertIn("no hay una talla adecuada", respuesta.json()["error"])

    def test_recomendar_y_pedidos_solo_aceptan_post(self):
        for ruta in ("recomendar", "pedidos"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(f"/uniformes/{ruta}/").status_code, 405)


class RegistrarPedido(BaseApi):
    ruta = "pedidos"

    def test_registra_el_pedido_con_la_talla_corregida_y_un_folio(self):
        respuesta = self.post(cuerpo_valido(self.sueter.id))
        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(datos["preferida_por_modelo"], "12")
        self.assertEqual(datos["talla"], "14")
        self.assertTrue(datos["corregida_por_reglas"])
        self.assertEqual(datos["estado"], "registrado")
        self.assertEqual(datos["nombre_alumno"], "Ana")
        self.assertEqual(datos["prenda"]["id"], self.sueter.id)

    def test_lo_que_se_registra_es_lo_que_se_vio_en_la_recomendacion(self):
        visto = self.post(cuerpo_valido(self.sueter.id), ruta="recomendar").json()
        registrado = self.post(cuerpo_valido(self.sueter.id)).json()
        for campo in ("talla", "confianza", "preferida_por_modelo", "corregida_por_reglas", "motivo", "ranking", "descartadas"):
            with self.subTest(campo=campo):
                self.assertEqual(registrado[campo], visto[campo])

    def test_el_servidor_ignora_la_talla_que_mande_el_cliente(self):
        respuesta = self.post(cuerpo_valido(self.sueter.id, talla="99", confianza=1, corregida_por_reglas=False))
        self.assertEqual(respuesta.json()["talla"], "14")

    def test_registra_cada_pedido_con_un_folio_unico(self):
        antes = Pedido.objects.count()
        primero = self.post(cuerpo_valido(self.sueter.id)).json()["folio"]
        segundo = self.post(cuerpo_valido(self.sueter.id)).json()["folio"]
        self.assertEqual(Pedido.objects.count(), antes + 2)
        self.assertRegex(primero, r"^[0-9A-F]{8}$")
        self.assertNotEqual(primero, segundo)

    def test_el_nombre_del_alumno_es_opcional_y_se_recorta(self):
        sin_nombre = cuerpo_valido(self.sueter.id)
        del sin_nombre["nombre_alumno"]
        self.assertEqual(self.post(sin_nombre).json()["nombre_alumno"], "")
        largo = self.post(cuerpo_valido(self.sueter.id, nombre_alumno="x" * 200)).json()
        self.assertEqual(len(largo["nombre_alumno"]), 80)

    def test_un_texto_con_sql_se_guarda_como_texto(self):
        texto = "'; DROP TABLE uniformes_prenda; --"
        self.post(cuerpo_valido(self.sueter.id, nombre_alumno=texto))
        self.assertEqual(Pedido.objects.filter(nombre_alumno=texto).count(), 1)
        self.assertTrue(Prenda.objects.exists())

    def test_un_alumno_mayor_en_secundaria_y_preparatoria_se_registra(self):
        preparatoria = Prenda.objects.get(nombre="Playera polo", nivel="preparatoria")
        for prenda, edad in ((self.polo, 19), (preparatoria, 24)):
            with self.subTest(nivel=prenda.nivel, edad=edad):
                respuesta = self.post(cuerpo_valido(prenda.id, edad_anios=edad, estatura_cm=165, peso_kg=55, crecimiento=0))
                self.assertEqual(respuesta.status_code, 201)

    def test_un_error_no_registra_pedidos(self):
        antes = Pedido.objects.count()
        self.post(cuerpo_valido(self.sueter.id, edad_anios=20))
        self.post(cuerpo_valido(self.sueter.id, genero="otro"))
        self.post_crudo("no es json")
        preescolar = Prenda.objects.get(nombre="Playera polo", nivel="preescolar")
        self.post(cuerpo_valido(preescolar.id, genero="nino", edad_anios=6, estatura_cm=135, peso_kg=30, crecimiento=0))
        self.assertEqual(Pedido.objects.count(), antes)


class EntradasInvalidas(BaseApi):
    rutas = ("recomendar", "pedidos")

    def assert_400(self, respuesta, contiene=None):
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta["Content-Type"], "application/json")
        if contiene:
            self.assertIn(contiene, json.dumps(respuesta.json(), ensure_ascii=False))

    def en_las_dos_rutas(self, datos, contiene=None, crudo=False):
        for ruta in self.rutas:
            with self.subTest(ruta=ruta):
                respuesta = self.post_crudo(datos, ruta) if crudo else self.post(datos, ruta)
                self.assert_400(respuesta, contiene)

    def test_json_mal_formado(self):
        self.en_las_dos_rutas("{no es json", "el cuerpo debe ser JSON", crudo=True)

    def test_cuerpo_que_no_esta_en_utf8(self):
        self.en_las_dos_rutas(b"\xff\xfe\xfa", "el cuerpo debe ser JSON", crudo=True)

    def test_json_demasiado_anidado(self):
        self.en_las_dos_rutas("[" * 100_000, "el cuerpo debe ser JSON", crudo=True)

    def test_el_cuerpo_debe_ser_un_objeto(self):
        self.en_las_dos_rutas("[1, 2]", "debe ser un objeto JSON", crudo=True)

    def test_prenda_id_debe_ser_un_entero(self):
        for valor in (None, "10", 1.5, True, [1]):
            with self.subTest(valor=valor):
                self.en_las_dos_rutas(cuerpo_valido(valor), "prenda_id debe ser un número entero")

    def test_prenda_inexistente(self):
        self.en_las_dos_rutas(cuerpo_valido(999999), "prenda_id no existe")

    def test_faltan_campos(self):
        datos = cuerpo_valido(self.sueter.id)
        del datos["estatura_cm"], datos["genero"]
        for ruta in self.rutas:
            with self.subTest(ruta=ruta):
                respuesta = self.post(datos, ruta)
                self.assert_400(respuesta, "faltan campos")
                self.assertEqual(set(respuesta.json()["campos"]), {"estatura_cm", "genero"})

    def test_medidas_que_no_son_numeros(self):
        for valor in ("alto", None, [138], {"a": 1}):
            with self.subTest(valor=valor):
                self.en_las_dos_rutas(cuerpo_valido(self.sueter.id, estatura_cm=valor), "debe ser un número")

    def test_medidas_fuera_de_rango(self):
        for campo, valor in (("estatura_cm", 30), ("estatura_cm", 250), ("peso_kg", 2), ("edad_anios", 40)):
            with self.subTest(campo=campo, valor=valor):
                self.en_las_dos_rutas(cuerpo_valido(self.sueter.id, **{campo: valor}), "debe estar entre")

    def test_nan_y_numeros_gigantes(self):
        self.en_las_dos_rutas(json.dumps(cuerpo_valido(self.sueter.id, estatura_cm=float("nan"))), crudo=True)
        self.en_las_dos_rutas(json.dumps(cuerpo_valido(self.sueter.id)).replace("138", "1" + "0" * 400), crudo=True)

    def test_genero_y_ajuste_invalidos(self):
        self.en_las_dos_rutas(cuerpo_valido(self.sueter.id, genero="otro"), "genero debe ser")
        self.en_las_dos_rutas(cuerpo_valido(self.sueter.id, ajuste="enorme"), "ajuste debe ser")

    def test_crecimiento_debe_ser_0_o_1(self):
        self.en_las_dos_rutas(cuerpo_valido(self.sueter.id, crecimiento=2), "crecimiento debe ser 0 o 1")


class ElegirModelo(BaseApi):
    def test_lista_los_tres_modelos_con_el_arbol_predeterminado(self):
        respuesta = self.client.get("/uniformes/modelos/")
        self.assertEqual(respuesta.status_code, 200)
        modelos = respuesta.json()["modelos"]
        self.assertEqual([m["clave"] for m in modelos], ["arbol", "bosque", "red"])
        self.assertEqual([m["clave"] for m in modelos if m["predeterminado"]], ["arbol"])

    def test_sin_modelo_se_usa_el_arbol(self):
        datos = self.post(cuerpo_valido(self.sueter.id)).json()
        self.assertEqual(datos["modelo"], "arbol")

    def test_los_tres_modelos_responden_y_las_reglas_corrigen_igual(self):
        # Caso estrella: los tres prefieren la 12, que está agotada, y las reglas dan la 14.
        for modelo in ("arbol", "bosque", "red"):
            with self.subTest(modelo=modelo):
                respuesta = self.post(cuerpo_valido(self.sueter.id, modelo=modelo))
                self.assertEqual(respuesta.status_code, 200)
                datos = respuesta.json()
                self.assertEqual(datos["modelo"], modelo)
                self.assertEqual(datos["preferida_por_modelo"], "12")
                self.assertEqual(datos["talla"], "14")
                self.assertTrue(datos["corregida_por_reglas"])

    def test_el_pedido_guarda_el_modelo_que_se_uso(self):
        creado = self.registrar(cuerpo_valido(self.sueter.id, modelo="bosque")).json()
        self.assertEqual(creado["modelo"], "bosque")
        self.assertEqual(Pedido.objects.get(folio=creado["folio"]).modelo, "bosque")
        consultado = self.client.get(f"/uniformes/pedidos/{creado['folio']}/").json()
        self.assertEqual(consultado["modelo"], "bosque")

    def test_modelo_desconocido_da_400_sin_registrar(self):
        antes = Pedido.objects.count()
        for valor in ("svm", "", 3, None, ["arbol"]):
            with self.subTest(valor=valor):
                respuesta = self.registrar(cuerpo_valido(self.sueter.id, modelo=valor))
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn("arbol, bosque, red", respuesta.json()["error"])
        self.assertEqual(Pedido.objects.count(), antes)


class ConsultaPorFolio(BaseApi):
    def test_devuelve_el_mismo_pedido_que_se_registro(self):
        creado = self.registrar(cuerpo_valido(self.sueter.id)).json()
        consultado = self.client.get(f"/uniformes/pedidos/{creado['folio']}/")
        self.assertEqual(consultado.status_code, 200)
        self.assertEqual(consultado.json(), creado)

    def test_el_folio_no_distingue_mayusculas(self):
        folio = self.registrar(cuerpo_valido(self.sueter.id)).json()["folio"]
        self.assertEqual(self.client.get(f"/uniformes/pedidos/{folio.lower()}/").status_code, 200)

    def test_folio_que_no_existe(self):
        respuesta = self.client.get("/uniformes/pedidos/00000000/")
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta.json(), {"error": "folio no encontrado"})


class Cors(BaseApi):
    def test_un_origen_local_recibe_permiso(self):
        respuesta = self.client.get("/uniformes/estado/", HTTP_ORIGIN="http://localhost:5000")
        self.assertEqual(respuesta["Access-Control-Allow-Origin"], "http://localhost:5000")

    def test_un_origen_externo_no_recibe_permiso(self):
        respuesta = self.client.get("/uniformes/estado/", HTTP_ORIGIN="http://ejemplo.invalid")
        self.assertNotIn("Access-Control-Allow-Origin", respuesta)

    def test_la_peticion_previa_options_se_contesta(self):
        for ruta in ("recomendar", "pedidos"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.options(f"/uniformes/{ruta}/", HTTP_ORIGIN="http://127.0.0.1:5000")
                self.assertEqual(respuesta.status_code, 204)
                self.assertIn("POST", respuesta["Access-Control-Allow-Methods"])
