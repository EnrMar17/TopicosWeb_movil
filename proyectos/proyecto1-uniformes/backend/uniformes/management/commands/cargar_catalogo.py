from django.core.management.base import BaseCommand

from uniformes.models import Existencia, Prenda
from uniformes.reglas import TALLAS_POR_NIVEL

# (nombre, descripcion, precio por nivel)
PRENDAS = [
    ("Playera polo", "Playera polo institucional con escudo bordado.", {"preescolar": 150, "primaria": 170, "secundaria": 190, "preparatoria": 210}),
    ("Pantalón", "Pantalón de vestir azul marino, tela resistente.", {"secundaria": 260, "preparatoria": 280}),
    ("Falda", "Falda de tablones a cuadros.", {"primaria": 230, "secundaria": 250}),
    ("Suéter", "Suéter azul marino con escudo.", {"preescolar": 240, "primaria": 270, "secundaria": 300, "preparatoria": 320}),
    ("Pants deportivo", "Pants de educación física, chamarra y pantalón.", {"preescolar": 330, "primaria": 360, "secundaria": 390, "preparatoria": 420}),
    ("Short deportivo", "Short para educación física.", {"primaria": 120, "secundaria": 130}),
]

# Piezas agotadas a propósito para probar la corrección por reglas: (prenda, nivel, talla).
AGOTADAS = {("Suéter", "primaria", "12"), ("Playera polo", "primaria", "10"), ("Pantalón", "secundaria", "CH")}


class Command(BaseCommand):
    help = "Carga el catálogo de uniformes y sus existencias de prueba."

    def handle(self, *args, **opciones):
        # Si ya hay catálogo (por ejemplo, el de db.sqlite3) no se toca: los pedidos dependen de él.
        if Prenda.objects.exists():
            self.stdout.write("El catálogo ya está cargado; no se cambió nada.")
            return
        total = 0
        for nombre, descripcion, precios in PRENDAS:
            for nivel, precio in precios.items():
                prenda = Prenda.objects.create(
                    nombre=nombre, descripcion=descripcion, nivel=nivel, precio_mxn=precio
                )
                for talla in TALLAS_POR_NIVEL[nivel]:
                    cantidad = 0 if (nombre, nivel, talla) in AGOTADAS else 12
                    Existencia.objects.create(prenda=prenda, talla=talla, cantidad=cantidad)
                total += 1
        self.stdout.write(f"{total} prendas cargadas.")
