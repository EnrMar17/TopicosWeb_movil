from django.urls import path

from . import views

urlpatterns = [
    path("estado/", views.estado, name="estado"),
    path("modelos/", views.listar_modelos, name="modelos"),
    path("catalogo/", views.listar_catalogo, name="catalogo"),
    path("catalogo/<int:prenda_id>/", views.detalle_prenda, name="detalle_prenda"),
    path("recomendar/", views.recomendar, name="recomendar"),
    path("pedidos/", views.crear_pedido, name="crear_pedido"),
    path("asistente/", views.asistente, name="asistente"),
    path("pedidos/<str:folio>/", views.pedido_por_folio, name="pedido_por_folio"),
]
