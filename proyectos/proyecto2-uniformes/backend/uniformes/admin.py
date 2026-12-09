from django.contrib import admin

from .models import Existencia, Pedido, Prenda

admin.site.register(Prenda)
admin.site.register(Existencia)
admin.site.register(Pedido)
