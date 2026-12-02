"""Acceso a datos: las vistas no hablan con el ORM directamente."""

import unicodedata

from .models import Existencia, Pedido, Prenda


def _sin_acentos(texto):
    """"Suéter" -> "sueter", para comparar sin importar acentos ni mayúsculas."""
    separado = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in separado if not unicodedata.combining(c))


class RepositorioCatalogo:
    def listar(self, texto="", nivel=""):
        prendas = Prenda.objects.all().order_by("nivel", "nombre")
        if nivel:
            prendas = prendas.filter(nivel=nivel)
        if not texto:
            return list(prendas)
        # SQLite no ignora acentos, así que se compara aquí; el catálogo es pequeño.
        buscado = _sin_acentos(texto)
        return [
            p for p in prendas
            if buscado in _sin_acentos(p.nombre) or buscado in _sin_acentos(p.descripcion)
        ]

    def obtener(self, prenda_id):
        return Prenda.objects.filter(pk=prenda_id).first()

    def existencias(self, prenda):
        return prenda.existencias.order_by("id")

    def tallas_agotadas(self, prenda):
        """Tallas sin piezas de esta prenda (las que existen en el catálogo con cantidad 0)."""
        return tuple(
            Existencia.objects.filter(prenda=prenda, cantidad=0).values_list("talla", flat=True)
        )


class RepositorioPedidos:
    def crear(self, **datos):
        return Pedido.objects.create(**datos)

    def por_folio(self, folio):
        return Pedido.objects.select_related("prenda").filter(folio=folio).first()
