import secrets

from django.db import models

NIVELES = [
    ("preescolar", "Preescolar"),
    ("primaria", "Primaria"),
    ("secundaria", "Secundaria"),
    ("preparatoria", "Preparatoria"),
]


class Prenda(models.Model):
    nombre = models.CharField(max_length=80)
    descripcion = models.TextField(blank=True)
    nivel = models.CharField(max_length=20, choices=NIVELES)
    precio_mxn = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return f"{self.nombre} ({self.nivel})"


class Existencia(models.Model):
    prenda = models.ForeignKey(Prenda, on_delete=models.CASCADE, related_name="existencias")
    talla = models.CharField(max_length=3)
    cantidad = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("prenda", "talla")

    def __str__(self):
        return f"{self.prenda.nombre} talla {self.talla}: {self.cantidad}"


def generar_folio():
    return secrets.token_hex(4).upper()


class Pedido(models.Model):
    folio = models.CharField(max_length=8, unique=True, default=generar_folio)
    prenda = models.ForeignKey(Prenda, on_delete=models.PROTECT, related_name="pedidos")
    nombre_alumno = models.CharField(max_length=80, blank=True)

    # Lo que se le pidió al modelo
    estatura_cm = models.FloatField()
    peso_kg = models.FloatField()
    edad_anios = models.FloatField()
    genero = models.CharField(max_length=10)
    nivel = models.CharField(max_length=20)
    ajuste = models.CharField(max_length=10)
    crecimiento = models.BooleanField(default=False)

    # Lo que respondió el servidor
    modelo = models.CharField(max_length=10, default="arbol")
    talla = models.CharField(max_length=3)
    confianza = models.FloatField()
    preferida_por_modelo = models.CharField(max_length=3)
    corregida_por_reglas = models.BooleanField(default=False)
    motivo = models.TextField()
    ranking = models.JSONField(default=list)
    descartadas = models.JSONField(default=list)

    estado = models.CharField(max_length=20, default="registrado")
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.folio} - {self.prenda.nombre} talla {self.talla}"
