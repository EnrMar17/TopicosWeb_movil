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

# Los modelos se cargan al arrancar el servidor, para que la primera petición no tenga que esperar.
from uniformes.recomendador import obtener_recomendador  # noqa: E402

try:
    obtener_recomendador()
except FileNotFoundError:
    pass  # falta entrenar: la API lo informa cuando se le pide
