import numpy as np
from django.test import SimpleTestCase

from uniformes.recomendador import (
    RecomendadorModelo,
    RecomendadorIA,
    SinRecomendacion,
    obtener_recomendador,
)
from uniformes.reglas import TALLAS_POR_NIVEL


def alumno(**cambios):
    datos = {
        "estatura_cm": 138, "peso_kg": 34, "edad_anios": 9.5, "genero": "nina",
        "nivel": "primaria", "ajuste": "normal", "crecimiento": 0,
    }
    datos.update(cambios)
    return datos


class ModeloFalso:
    classes_ = np.array(["10", "12", "14"])

    def predict_proba(self, tabla):
        return np.array([[0.05, 0.90, 0.05]])


class ModeloQuePrefiere:
    classes_ = np.array(["4", "6", "8", "10", "12"])

    def __init__(self, talla):
        self.talla = talla

    def predict_proba(self, tabla):
        return np.array([[0.90 if t == self.talla else 0.025 for t in self.classes_]])


def recomendador_con_modelo_falso(modelo=None):
    recomendador = RecomendadorModelo.__new__(RecomendadorModelo)  # sin cargar el .joblib
    recomendador._modelo = modelo or ModeloFalso()
    recomendador.clave, recomendador.nombre = "arbol", "árbol de decisión"
    return recomendador


class LogicaDeCorreccion(SimpleTestCase):
    def setUp(self):
        self.recomendador = recomendador_con_modelo_falso()

    def test_si_la_talla_preferida_se_puede_vender_no_hay_correccion(self):
        sugerencia = self.recomendador.sugerir(alumno())
        self.assertEqual(sugerencia.talla, "12")
        self.assertFalse(sugerencia.corregida_por_reglas)
        self.assertEqual(sugerencia.preferida_por_modelo, "12")
        self.assertAlmostEqual(sugerencia.confianza, 0.90)
        self.assertEqual(sugerencia.descartadas, [])

    def test_talla_agotada_con_crecimiento_sube_una_talla(self):
        sugerencia = self.recomendador.sugerir(alumno(crecimiento=1), agotadas=("12",))
        self.assertEqual(sugerencia.talla, "14")
        self.assertTrue(sugerencia.corregida_por_reglas)
        self.assertEqual(sugerencia.preferida_por_modelo, "12")
        self.assertIn("una talla arriba", sugerencia.motivo)
        self.assertEqual(sugerencia.descartadas[0]["talla"], "12")
        self.assertIn("agotada", sugerencia.descartadas[0]["razon"])

    def test_sin_holgura_tambien_prueba_arriba_primero(self):
        sugerencia = self.recomendador.sugerir(alumno(), agotadas=("12",))
        self.assertEqual(sugerencia.talla, "14")

    def test_sin_holgura_baja_solo_si_la_de_arriba_tampoco_esta(self):
        sugerencia = self.recomendador.sugerir(alumno(), agotadas=("12", "14"))
        self.assertEqual(sugerencia.talla, "10")
        self.assertIn("una talla abajo", sugerencia.motivo)
        self.assertEqual([d["talla"] for d in sugerencia.descartadas], ["12", "14"])

    def test_con_crecimiento_nunca_baja(self):
        with self.assertRaises(SinRecomendacion) as contexto:
            self.recomendador.sugerir(alumno(crecimiento=1), agotadas=("12", "14"))
        self.assertEqual(contexto.exception.codigo, 409)
        self.assertIn("no hay una talla adecuada", str(contexto.exception))

    def test_con_ajuste_holgado_nunca_baja(self):
        with self.assertRaises(SinRecomendacion) as contexto:
            self.recomendador.sugerir(alumno(ajuste="holgado"), agotadas=("12", "14"))
        self.assertEqual(contexto.exception.codigo, 409)

    def test_datos_sin_sentido_dan_422_antes_de_consultar_el_modelo(self):
        with self.assertRaises(SinRecomendacion) as contexto:
            self.recomendador.sugerir(alumno(edad_anios=20))
        self.assertEqual(contexto.exception.codigo, 422)

    def test_el_ranking_solo_trae_tallas_con_probabilidad(self):
        sugerencia = self.recomendador.sugerir(alumno())
        self.assertEqual([r["talla"] for r in sugerencia.ranking], ["12", "10", "14"])


class TallasQueElNivelNoFabrica(SimpleTestCase):
    def preescolar(self, **cambios):
        return alumno(nivel="preescolar", edad_anios=6, estatura_cm=135, peso_kg=30, **cambios)

    def test_una_talla_mayor_a_la_del_nivel_no_se_baja(self):
        recomendador = recomendador_con_modelo_falso(ModeloQuePrefiere("10"))
        with self.assertRaises(SinRecomendacion) as contexto:
            recomendador.sugerir(self.preescolar())
        self.assertEqual(contexto.exception.codigo, 409)
        mensaje = str(contexto.exception)
        self.assertIn("llegan hasta la 8", mensaje)
        self.assertIn("consulta en tienda", mensaje)
        self.assertNotIn("primaria", mensaje)

    def test_con_crecimiento_o_ajuste_holgado_tampoco(self):
        recomendador = recomendador_con_modelo_falso(ModeloQuePrefiere("10"))
        for cambios in ({"crecimiento": 1}, {"ajuste": "holgado"}):
            with self.subTest(cambios=cambios), self.assertRaises(SinRecomendacion) as contexto:
                recomendador.sugerir(self.preescolar(**cambios))
            self.assertEqual(contexto.exception.codigo, 409)

    def test_la_mayor_talla_del_nivel_se_ofrece_sin_problema(self):
        sugerencia = recomendador_con_modelo_falso(ModeloQuePrefiere("8")).sugerir(self.preescolar())
        self.assertEqual(sugerencia.talla, "8")
        self.assertFalse(sugerencia.corregida_por_reglas)

    def test_si_la_talla_es_menor_que_la_del_nivel_se_sube(self):
        # La 4 no se fabrica en primaria (empieza en la 6): se ofrece la de arriba.
        sugerencia = recomendador_con_modelo_falso(ModeloQuePrefiere("4")).sugerir(alumno())
        self.assertEqual(sugerencia.talla, "6")
        self.assertTrue(sugerencia.corregida_por_reglas)
        self.assertIn("una talla arriba", sugerencia.motivo)


class ModeloReal(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.recomendador = obtener_recomendador()

    def test_cumple_la_interfaz(self):
        self.assertIsInstance(self.recomendador, RecomendadorIA)

    def test_la_confianza_es_una_probabilidad(self):
        sugerencia = self.recomendador.sugerir(alumno())
        self.assertGreaterEqual(sugerencia.confianza, 0)
        self.assertLessEqual(sugerencia.confianza, 1)

    def test_el_ranking_esta_ordenado_de_mayor_a_menor(self):
        confianzas = [r["confianza"] for r in self.recomendador.sugerir(alumno()).ranking]
        self.assertEqual(confianzas, sorted(confianzas, reverse=True))

    def test_un_alumno_mayor_en_secundaria_o_preparatoria_recibe_su_talla(self):
        for nivel, edad in (("secundaria", 19), ("preparatoria", 24)):
            with self.subTest(nivel=nivel):
                sugerencia = self.recomendador.sugerir(
                    alumno(nivel=nivel, edad_anios=edad, estatura_cm=165, peso_kg=55)
                )
                self.assertIn(sugerencia.talla, TALLAS_POR_NIVEL[nivel])

    def test_un_alumno_de_primaria_que_se_inscribio_tarde_recibe_su_talla(self):
        sugerencia = self.recomendador.sugerir(
            alumno(genero="nino", edad_anios=14, estatura_cm=150, peso_kg=42)
        )
        self.assertIn(sugerencia.talla, TALLAS_POR_NIVEL["primaria"])

    def test_la_edad_casi_no_cambia_la_talla(self):
        tallas = {
            self.recomendador.sugerir(alumno(nivel="secundaria", edad_anios=e, estatura_cm=165, peso_kg=55)).talla
            for e in (14, 16, 19, 22)
        }
        self.assertEqual(len(tallas), 1)

    def test_la_misma_entrada_da_siempre_la_misma_respuesta(self):
        self.assertEqual(self.recomendador.sugerir(alumno()), self.recomendador.sugerir(alumno()))


class LosTresModelos(SimpleTestCase):
    def test_cada_clave_carga_su_modelo_una_sola_vez(self):
        for clave in ("arbol", "bosque", "red"):
            with self.subTest(modelo=clave):
                recomendador = obtener_recomendador(clave)
                self.assertIs(recomendador, obtener_recomendador(clave))
                self.assertEqual(recomendador.clave, clave)
        self.assertIs(obtener_recomendador(), obtener_recomendador("arbol"))

    def test_la_sugerencia_dice_que_modelo_la_dio(self):
        for clave, nombre in (("arbol", "árbol"), ("bosque", "random forest"), ("red", "red neuronal")):
            with self.subTest(modelo=clave):
                sugerencia = obtener_recomendador(clave).sugerir(alumno())
                self.assertEqual(sugerencia.modelo, clave)
                self.assertIn(nombre, sugerencia.motivo)

    def test_todos_respetan_las_tallas_del_nivel(self):
        for clave in ("arbol", "bosque", "red"):
            for nivel, (edad, estatura, peso) in {
                "preescolar": (4, 105, 17), "primaria": (9, 135, 30),
                "secundaria": (13, 155, 48), "preparatoria": (16, 168, 60),
            }.items():
                with self.subTest(modelo=clave, nivel=nivel):
                    sugerencia = obtener_recomendador(clave).sugerir(
                        alumno(nivel=nivel, edad_anios=edad, estatura_cm=estatura, peso_kg=peso)
                    )
                    self.assertIn(sugerencia.talla, TALLAS_POR_NIVEL[nivel])

    def test_el_ranking_no_muestra_migajas(self):
        for clave in ("arbol", "bosque", "red"):
            with self.subTest(modelo=clave):
                ranking = obtener_recomendador(clave).sugerir(alumno()).ranking
                self.assertTrue(all(r["confianza"] >= 0.01 for r in ranking))

    def test_el_caso_estrella_se_corrige_con_los_tres(self):
        for clave in ("arbol", "bosque", "red"):
            with self.subTest(modelo=clave):
                sugerencia = obtener_recomendador(clave).sugerir(alumno(crecimiento=1), agotadas=("12",))
                self.assertEqual((sugerencia.preferida_por_modelo, sugerencia.talla), ("12", "14"))
