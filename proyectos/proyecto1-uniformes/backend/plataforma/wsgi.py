"""
WSGI config for plataforma project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'plataforma.settings')

application = get_wsgi_application()

# El árbol (el modelo predeterminado) se carga al arrancar, para que la primera petición no espere.
from uniformes.recomendador import obtener_recomendador  # noqa: E402

try:
    obtener_recomendador()
except FileNotFoundError:
    pass  # falta entrenar; se notará en la primera petición que lo use
