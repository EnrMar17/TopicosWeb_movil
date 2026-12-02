"""CORS mínimo para desarrollo: Flutter web (otro puerto) llama a esta API.

Solo acepta orígenes locales (localhost / 127.0.0.1, cualquier puerto). No abre la API a
cualquier origen.
"""

import re

from django.http import HttpResponse

ORIGEN_LOCAL = re.compile(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$")


class CorsLocalMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origen = request.headers.get("Origin", "")
        if request.method == "OPTIONS" and origen:
            respuesta = HttpResponse(status=204)
        else:
            respuesta = self.get_response(request)

        if ORIGEN_LOCAL.match(origen):
            respuesta["Access-Control-Allow-Origin"] = origen
            respuesta["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            respuesta["Access-Control-Allow-Headers"] = "Content-Type"
            respuesta["Vary"] = "Origin"
        return respuesta
