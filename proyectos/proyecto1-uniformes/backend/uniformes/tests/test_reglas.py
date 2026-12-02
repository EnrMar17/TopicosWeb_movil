"""Pruebas de las reglas del negocio. No usan el modelo ni la base de datos."""

from django.test import SimpleTestCase

from uniformes import reglas


def alumno(**cambios):
    datos = {
        "estatura_cm": 138, "peso_kg": 34, "edad_anios": 9.5, "genero": "nina",
        "nivel": "primaria", "ajuste": "normal", "crecimiento": 0,
    }
    datos.update(cambios)
    return datos


class RechazoDeDatos(SimpleTestCase):
    """Reglas 1 y 2: datos que no tienen sentido."""

    def test_datos_validos_no_se_rechazan(self):
        self.assertIsNone(reglas.razon_rechazo(alumno()))

    def test_edad_debe_corresponder_al_nivel(self):
        razon = reglas.razon_rechazo(alumno(edad_anios=20))
        self.assertIn("no corresponde a primaria", razon)

    def test_primaria_acepta_a_quien_se_inscribe_tarde_hasta_los_14(self):
        # Primaria atiende de 5 a 14 años (6 a 12 más margen para quien entra tarde).
        self.assertIsNone(reglas.razon_rechazo(alumno(edad_anios=13.5)))
        self.assertIsNone(reglas.razon_rechazo(alumno(edad_anios=14)))
        self.assertIsNotNone(reglas.razon_rechazo(alumno(edad_anios=14.5)))
        self.assertIsNone(reglas.razon_rechazo(alumno(edad_anios=5)))
        self.assertIsNotNone(reglas.razon_rechazo(alumno(edad_anios=4.9)))

    def test_en_secundaria_y_preparatoria_se_aceptan_alumnos_mayores(self):
        # Hay quien regresa a estudiar o empieza tarde: la edad no los deja fuera.
        self.assertIsNone(reglas.razon_rechazo(alumno(nivel="secundaria", edad_anios=19)))
        self.assertIsNone(reglas.razon_rechazo(alumno(nivel="preparatoria", edad_anios=25)))
        self.assertIsNone(reglas.razon_rechazo(alumno(nivel="preparatoria", estatura_cm=170, peso_kg=65, edad_anios=22)))

    def test_preescolar_y_primaria_siguen_con_edades_estrictas(self):
        self.assertIsNotNone(reglas.razon_rechazo(alumno(nivel="preescolar", edad_anios=9)))
        self.assertIsNotNone(reglas.razon_rechazo(alumno(nivel="primaria", edad_anios=16)))

    def test_los_niveles_altos_siguen_rechazando_a_los_muy_chicos(self):
        self.assertIsNotNone(reglas.razon_rechazo(alumno(nivel="secundaria", edad_anios=8)))
        self.assertIsNotNone(reglas.razon_rechazo(alumno(nivel="preparatoria", edad_anios=10)))

    def test_estatura_y_peso_deben_ser_creibles(self):
        razon = reglas.razon_rechazo(alumno(estatura_cm=138, peso_kg=8))
        self.assertIn("no forman una combinación creíble", razon)
        razon = reglas.razon_rechazo(alumno(estatura_cm=100, peso_kg=80))
        self.assertIn("no forman una combinación creíble", razon)


class TallasQueSePuedenVender(SimpleTestCase):
    def test_talla_que_no_se_fabrica_para_el_nivel(self):
        razon = reglas.razon_descarte("CH", alumno())
        self.assertEqual(razon, "la talla CH no se fabrica para primaria")

    def test_talla_agotada(self):
        razon = reglas.razon_descarte("12", alumno(), agotadas=("12",))
        self.assertEqual(razon, "la talla 12 está agotada")

    def test_talla_posible(self):
        self.assertIsNone(reglas.razon_descarte("12", alumno(), agotadas=("14",)))


class Alternativas(SimpleTestCase):
    """Reglas 3 y 4: primero una talla arriba; solo se baja si no se pidió holgura."""

    def test_sin_holgura_prueba_arriba_y_luego_abajo(self):
        self.assertEqual(reglas.alternativas("12", alumno()), ["14", "10"])

    def test_con_crecimiento_solo_sube(self):
        self.assertEqual(reglas.alternativas("12", alumno(crecimiento=1)), ["14"])

    def test_con_ajuste_holgado_solo_sube(self):
        self.assertEqual(reglas.alternativas("12", alumno(ajuste="holgado")), ["14"])

    def test_nunca_se_ofrece_a_mas_de_una_talla(self):
        for preferida in reglas.TALLAS:
            for alternativa in reglas.alternativas(preferida, alumno()):
                distancia = abs(reglas.TALLAS.index(alternativa) - reglas.TALLAS.index(preferida))
                self.assertEqual(distancia, 1)

    def test_en_los_extremos_no_se_sale_de_la_lista(self):
        self.assertEqual(reglas.alternativas("4", alumno(nivel="preescolar")), ["6"])
        self.assertEqual(reglas.alternativas("G", alumno(nivel="preparatoria")), ["M"])
        self.assertEqual(reglas.alternativas("G", alumno(nivel="preparatoria", crecimiento=1)), [])

    def test_si_la_preferida_pasa_de_la_mayor_del_nivel_no_se_baja(self):
        # En preescolar se fabrica hasta la 8: bajar de la 10 a la 8 le vendería un uniforme chico.
        self.assertEqual(reglas.alternativas("10", alumno(nivel="preescolar")), [])
        self.assertEqual(reglas.alternativas("14", alumno(nivel="preescolar", ajuste="ajustado")), [])
        self.assertEqual(reglas.alternativas("G", alumno()), [])

    def test_si_la_preferida_es_menor_que_la_menor_del_nivel_si_se_sube(self):
        self.assertEqual(reglas.alternativas("4", alumno()), ["6"])  # primaria empieza en la 6

    def test_la_mayor_talla_del_nivel_todavia_puede_bajar(self):
        self.assertEqual(reglas.alternativas("8", alumno(nivel="preescolar")), ["10", "6"])

    def test_pide_holgura(self):
        self.assertFalse(reglas.pide_holgura(alumno()))
        self.assertTrue(reglas.pide_holgura(alumno(crecimiento=1)))
        self.assertTrue(reglas.pide_holgura(alumno(ajuste="holgado")))


class OrientacionFueraDeNivel(SimpleTestCase):
    def test_talla_propia_del_nivel_no_necesita_orientacion(self):
        self.assertIsNone(reglas.orientacion_fuera_de_nivel("12", alumno()))

    def test_talla_mayor_a_las_que_llegan_al_nivel(self):
        texto = reglas.orientacion_fuera_de_nivel("16", alumno(edad_anios=12))
        self.assertIn("llegan hasta la 14", texto)
        self.assertIn("talla especial", texto)

    def test_nunca_manda_a_comprar_el_uniforme_de_otro_nivel(self):
        # Cada escuela maneja su uniforme: el de otro nivel no le serviría.
        for nivel in reglas.TALLAS_POR_NIVEL:
            for talla in reglas.TALLAS:
                with self.subTest(nivel=nivel, talla=talla):
                    texto = reglas.orientacion_fuera_de_nivel(talla, alumno(nivel=nivel, edad_anios=12))
                    for otro in reglas.TALLAS_POR_NIVEL:
                        if otro != nivel and texto:
                            self.assertNotIn(f"prenda en {otro}", texto)

    def test_talla_menor_a_las_que_empiezan_en_el_nivel(self):
        texto = reglas.orientacion_fuera_de_nivel("4", alumno(edad_anios=6))
        self.assertIn("empiezan en la 6", texto)

    def test_siempre_manda_a_consultar_en_tienda(self):
        texto = reglas.orientacion_fuera_de_nivel("G", alumno(edad_anios=9))
        self.assertIn("consulta en tienda", texto)
