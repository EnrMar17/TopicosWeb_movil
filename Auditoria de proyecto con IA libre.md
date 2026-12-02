# Auditoría con IA libre — Proyecto 1, uniformes escolares

**Enrique Martínez — 22121275**

## Objetivo

Usar tres modelos de IA como segundos revisores del proyecto, buscar riesgos y huecos, y comprobar en
el código cuáles de sus hallazgos son ciertos. Esta es la segunda ronda: la primera se
hizo sobre una versión que ya cambió, así que se repitió completa con el código que está en GitHub.

Es un recomendador de talla de uniforme escolar. Un monolito Django con SQLite carga un modelo `.joblib`
y aplica las reglas del negocio. La recomendación y el registro son dos pasos: `POST recomendar/` solo
calcula la talla y `POST pedidos/` la vuelve a calcular, registra el pedido y da el folio. La app Flutter
(web) solo consume esa API. Se corre con dos terminales: el servidor y la app.

## Herramientas

Usé Ollama 0.40.19 en mi computadora (local), así que el código no salió de ella.

| IA | Modelo | Dónde corre |
|---|---|---|
| A | `phi4-mini` | local |
| B | `qwen3.5:4b` | local |
| C | `llama3.2:3b` | local |

## 1. Paquete de contexto

Antes de armarlo revisé que en el proyecto no hubiera `.env`, `key.properties` ni archivos de llaves. En el
repositorio tampoco hay archivos `.claude`, `.venv` ni la base de datos.

| Qué les pasé | Qué dejé fuera |
|---|---|
| Dominio, arquitectura, endpoints y carpetas | Entrenamiento, datos y el archivo `.joblib` |
| Validación, `recomendar`, `pedidos` y consulta por folio (`views.py`) | `models.py`, `repositorio.py` y las pruebas |
| Recomendador y reglas del negocio | Pantallas de Flutter |
| Claves, hosts y middleware de `settings.py`, y `cors.py` | Análisis de patrones |
| Cliente HTTP de Flutter (URL y llamadas POST) | |

No incluí secretos: la única clave que aparece es el valor de desarrollo.

<details>
<summary>Ver el paquete de contexto</summary>

````text
# Paquete de contexto para la auditoria (sin secretos)

## Dominio y arquitectura
Proyecto universitario individual: uniformes escolares. El sistema recomienda la talla con un modelo .joblib (scikit-learn) y reglas del negocio.
Monolito Django con SQLite que expone JSON; la app Flutter (web) solo consume esa API. Se corre con dos terminales: runserver (API en :8000) y flutter run (la app en :5000).
La recomendacion y el registro son dos pasos: la app primero pide la talla y despues registra el pedido.

## Endpoints
GET /uniformes/estado/
GET /uniformes/catalogo/?q=&nivel=
GET /uniformes/catalogo/<id>/
POST /uniformes/recomendar/   (modelo + reglas; solo calcula la talla, no registra nada ni da folio; 400 datos mal armados; 422 datos sin sentido; 409 sin talla adecuada)
POST /uniformes/pedidos/      (vuelve a calcular en el servidor, registra el pedido y devuelve el folio; mismos errores)
GET /uniformes/pedidos/<folio>/

## Arbol de carpetas
requirements.txt
backend/ (manage.py, plataforma/{settings,urls}.py, uniformes/{views,models,repositorio,recomendador,reglas,cors,urls}.py, uniformes/modelo/modelo_tallas.joblib, uniformes/tests/)
entrenamiento/ (generar_dataset.py, entrenar_arbol.py, datos/alumnos_tallas.csv)
app/ (app Flutter: lib/{main,tema}.dart, modelos/, servicios/api_uniformes.dart, pantallas/, widgets/, test/)
capturas/

## Fragmento 1: backend/uniformes/views.py (validacion, recomendar, pedidos y consulta por folio)
```
def _leer_alumno(cuerpo, nivel):
    """Valida el cuerpo y devuelve (alumno, error)."""
    campos = ["estatura_cm", "peso_kg", "edad_anios", "genero", "ajuste"]
    faltantes = [c for c in campos if c not in cuerpo]
    if faltantes:
        return None, {"error": "faltan campos", "campos": faltantes}

    alumno = {}
    for campo, (minimo, maximo) in RANGOS.items():
        try:
            valor = float(cuerpo[campo])
        except (TypeError, ValueError, OverflowError):
            return None, {"error": f"el campo {campo} debe ser un número"}
        if not (minimo <= valor <= maximo):
            return None, {"error": f"el campo {campo} debe estar entre {minimo} y {maximo}"}
        alumno[campo] = valor

    if cuerpo["genero"] not in GENEROS:
        return None, {"error": "genero debe ser uno de: " + ", ".join(GENEROS)}
    if cuerpo["ajuste"] not in AJUSTES:
        return None, {"error": "ajuste debe ser uno de: " + ", ".join(AJUSTES)}

    alumno["genero"] = cuerpo["genero"]
    alumno["ajuste"] = cuerpo["ajuste"]
    alumno["nivel"] = nivel
    crecimiento = cuerpo.get("crecimiento", 0)
    if crecimiento not in (0, 1, True, False):
        return None, {"error": "crecimiento debe ser 0 o 1"}
    alumno["crecimiento"] = int(crecimiento)
    return alumno, None


def _calcular(request):
    """Valida la petición y le pide la talla al recomendador, sin guardar nada.

    Devuelve `((prenda, cuerpo, alumno, sugerencia), None)` o `(None, respuesta de error)`.
    """
    try:
        cuerpo = json.loads(request.body)
    except (ValueError, RecursionError):  # mal formado, no UTF-8 o demasiado anidado
        return None, _json({"error": "el cuerpo debe ser JSON"}, status=400)
    if not isinstance(cuerpo, dict):
        return None, _json({"error": "el cuerpo debe ser un objeto JSON"}, status=400)

    prenda_id = cuerpo.get("prenda_id")
    if not isinstance(prenda_id, int) or isinstance(prenda_id, bool):
        return None, _json({"error": "prenda_id debe ser un número entero"}, status=400)
    prenda = catalogo.obtener(prenda_id)
    if prenda is None:
        return None, _json({"error": "prenda_id no existe"}, status=400)

    alumno, error = _leer_alumno(cuerpo, prenda.nivel)
    if error:
        return None, _json(error, status=400)

    try:
        sugerencia = obtener_recomendador().sugerir(alumno, catalogo.tallas_agotadas(prenda))
    except SinRecomendacion as error:
        return None, _json({"error": str(error)}, status=error.codigo)
    return (prenda, cuerpo, alumno, sugerencia), None


def _recomendacion_a_dict(prenda, alumno, sugerencia):
    return {
        "prenda": _prenda_a_dict(prenda),
        "alumno": {
            "estatura_cm": alumno["estatura_cm"],
            "peso_kg": alumno["peso_kg"],
            "edad_anios": alumno["edad_anios"],
            "genero": alumno["genero"],
            "nivel": alumno["nivel"],
            "ajuste": alumno["ajuste"],
            "crecimiento": bool(alumno["crecimiento"]),
        },
        "talla": sugerencia.talla,
        "confianza": sugerencia.confianza,
        "preferida_por_modelo": sugerencia.preferida_por_modelo,
        "corregida_por_reglas": sugerencia.corregida_por_reglas,
        "motivo": sugerencia.motivo,
        "ranking": sugerencia.ranking,
        "descartadas": sugerencia.descartadas,
    }


@csrf_exempt
@require_POST
def recomendar(request):
    """Solo calcula la talla: no registra pedido ni da folio. Sirve para ver la recomendación antes."""
    resultado, error = _calcular(request)
    if error:
        return error
    prenda, _cuerpo, alumno, sugerencia = resultado
    return _json(_recomendacion_a_dict(prenda, alumno, sugerencia))


@csrf_exempt
@require_POST
def crear_pedido(request):
    """Vuelve a calcular en el servidor (no confía en lo que mostró la app), registra y da el folio."""
    resultado, error = _calcular(request)
    if error:
        return error
    prenda, cuerpo, alumno, sugerencia = resultado

    pedido = pedidos.crear(
        prenda=prenda,
        nombre_alumno=str(cuerpo.get("nombre_alumno") or "")[:80],
        estatura_cm=alumno["estatura_cm"],
        peso_kg=alumno["peso_kg"],
        edad_anios=alumno["edad_anios"],
        genero=alumno["genero"],
        nivel=alumno["nivel"],
        ajuste=alumno["ajuste"],
        crecimiento=bool(alumno["crecimiento"]),
        talla=sugerencia.talla,
        confianza=sugerencia.confianza,
        preferida_por_modelo=sugerencia.preferida_por_modelo,
        corregida_por_reglas=sugerencia.corregida_por_reglas,
        motivo=sugerencia.motivo,
        ranking=sugerencia.ranking,
        descartadas=sugerencia.descartadas,
    )
    return _json(_pedido_a_dict(pedido), status=201)


@require_GET
def pedido_por_folio(request, folio):
    pedido = pedidos.por_folio(folio.upper())
    if pedido is None:
        return _json({"error": "folio no encontrado"}, status=404)
    return _json(_pedido_a_dict(pedido))
```

## Fragmento 2: backend/uniformes/recomendador.py
```
class RecomendadorArbol(RecomendadorIA):
    """El modelo responde probabilidades; la plataforma solo entiende Sugerencia."""

    def __init__(self, ruta=RUTA_MODELO):
        self._modelo = joblib.load(ruta)

    def sugerir(self, alumno, agotadas=()):
        rechazo = razon_rechazo(alumno)
        if rechazo:
            raise SinRecomendacion(rechazo, 422)

        datos = pd.DataFrame([alumno], columns=CAMPOS)
        probabilidades = self._modelo.predict_proba(datos)[0]
        confianzas = {str(t): float(p) for t, p in zip(self._modelo.classes_, probabilidades)}
        ranking = sorted(confianzas.items(), key=lambda par: -par[1])
        # Solo se muestran las tallas con probabilidad real (el árbol da 0 a casi todas).
        ranking_visible = [{"talla": t, "confianza": round(p, 4)} for t, p in ranking if p > 0]
        preferida, confianza_preferida = ranking[0]

        razon = razon_descarte(preferida, alumno, agotadas)
        if razon is None:
            return Sugerencia(
                talla=preferida,
                confianza=confianza_preferida,
                preferida_por_modelo=preferida,
                corregida_por_reglas=False,
                motivo=f"árbol de decisión, confianza {confianza_preferida:.0%}",
                ranking=ranking_visible,
            )

        descartadas = [{"talla": preferida, "confianza": round(confianza_preferida, 4), "razon": razon}]
        for talla in alternativas(preferida, alumno):
            razon_alternativa = razon_descarte(talla, alumno, agotadas)
            if razon_alternativa is None:
                direccion = "arriba" if TALLAS.index(talla) > TALLAS.index(preferida) else "abajo"
                return Sugerencia(
                    talla=talla,
                    confianza=confianzas.get(talla, 0.0),
                    preferida_por_modelo=preferida,
                    corregida_por_reglas=True,
                    motivo=(
                        f"el modelo prefería la talla {preferida} ({confianza_preferida:.0%}), pero {razon}; "
                        f"las reglas de la tienda eligieron la {talla}, una talla {direccion}"
                    ),
                    ranking=ranking_visible,
                    descartadas=descartadas,
                )
            descartadas.append({
                "talla": talla,
                "confianza": round(confianzas.get(talla, 0.0), 4),
                "razon": razon_alternativa,
            })

        orientacion = orientacion_fuera_de_nivel(preferida, alumno) or (
            f"{razon} y no hay una talla cercana que se pueda ofrecer; consulta en tienda"
        )
        raise SinRecomendacion(f"no hay una talla adecuada: {orientacion}", 409)


@lru_cache(maxsize=1)
def obtener_recomendador() -> RecomendadorIA:
    return RecomendadorArbol()
```

## Fragmento 3: backend/uniformes/reglas.py
```
TALLAS = ("4", "6", "8", "10", "12", "14", "16", "CH", "M", "G")

# Tallas que se fabrican para el uniforme de cada nivel.
TALLAS_POR_NIVEL = {
    "preescolar": ("4", "6", "8"),
    "primaria": ("6", "8", "10", "12", "14"),
    "secundaria": ("10", "12", "14", "16", "CH", "M"),
    "preparatoria": ("14", "16", "CH", "M", "G"),
}

# Edades que se atienden en cada nivel. Preescolar es la del dataset más un año de margen; primaria
# llega a los 14 porque hay quien se inscribe tarde; secundaria y preparatoria llegan hasta los 25
# años (el máximo que acepta la API). La edad casi no cambia la talla: la deciden la estatura y el peso.
EDADES_POR_NIVEL = {
    "preescolar": (2, 7),
    "primaria": (5, 14),
    "secundaria": (11, 25),
    "preparatoria": (14, 25),
}

# Fuera de este rango lo más probable es un error de captura.
IMC_MINIMO, IMC_MAXIMO = 10, 45


def razon_rechazo(alumno):
    """Reglas 1 y 2: por qué no se debe recomendar con estos datos, o None si son válidos."""
    minimo, maximo = EDADES_POR_NIVEL[alumno["nivel"]]
    if not (minimo <= alumno["edad_anios"] <= maximo):
        return (
            f"la edad {alumno['edad_anios']:g} no corresponde a {alumno['nivel']} "
            f"(de {minimo} a {maximo} años); revisa la edad o elige la prenda de otro nivel"
        )
    imc = alumno["peso_kg"] / (alumno["estatura_cm"] / 100) ** 2
    if not (IMC_MINIMO <= imc <= IMC_MAXIMO):
        return (
            f"la estatura {alumno['estatura_cm']:g} cm y el peso {alumno['peso_kg']:g} kg "
            "no forman una combinación creíble; revisa las medidas"
        )
    return None


def razon_descarte(talla, alumno, agotadas=()):
    """Devuelve por qué la talla no se puede vender, o None si es posible."""
    if talla not in TALLAS_POR_NIVEL[alumno["nivel"]]:
        return f"la talla {talla} no se fabrica para {alumno['nivel']}"
    if talla in agotadas:
        return f"la talla {talla} está agotada"
    return None


def orientacion_fuera_de_nivel(talla, alumno):
    """Qué decirle al comprador cuando la talla de sus medidas no se fabrica en ese nivel.

    Devuelve None si la talla sí se fabrica para el nivel. No sugiere otro nivel: cada escuela
    maneja el suyo, y el uniforme de otro nivel no le serviría.
    """
    nivel = alumno["nivel"]
    propias = TALLAS_POR_NIVEL[nivel]
    if talla in propias:
        return None
    es_mayor = TALLAS.index(talla) > TALLAS.index(propias[-1])
    limite = f"llegan hasta la {propias[-1]}" if es_mayor else f"empiezan en la {propias[0]}"
    return (
        f"las medidas corresponden a la talla {talla}, pero en {nivel} las tallas {limite}. "
        "Revisa las medidas o consulta en tienda si pueden hacer una talla especial"
    )

def pide_holgura(alumno):
    return bool(alumno["crecimiento"]) or alumno["ajuste"] == "holgado"


def alternativas(preferida, alumno):
    """Reglas 3 y 4: tallas que se pueden ofrecer en lugar de la preferida, en orden."""
    indice = TALLAS.index(preferida)
    # Si la preferida es mayor que la mayor del nivel, bajar le vendería un uniforme chico.
    if indice > TALLAS.index(TALLAS_POR_NIVEL[alumno["nivel"]][-1]):
        return []
    pasos = (1,) if pide_holgura(alumno) else (1, -1)
    return [TALLAS[indice + paso] for paso in pasos if 0 <= indice + paso < len(TALLAS)]
```

## Fragmento 4: backend/plataforma/settings.py (claves, hosts y middleware)
```
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "solo-para-desarrollo")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

MIDDLEWARE = [
    'uniformes.cors.CorsLocalMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
```

## Fragmento 5: backend/uniformes/cors.py
```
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
```

## Fragmento 6: app/lib/servicios/api_uniformes.dart (URL y llamadas POST)
```
// Chrome: 127.0.0.1 (el backend corre en la misma PC).
// Se cambia al correr: flutter run -d chrome --dart-define=URL_BASE=http://127.0.0.1:8000
const urlBase = String.fromEnvironment('URL_BASE', defaultValue: 'http://127.0.0.1:8000');

const _raiz = '$urlBase/uniformes';
...
// POST recomendar/: el servidor corre el modelo con las reglas y devuelve la talla. No registra nada.
Future<Recomendacion> pedirRecomendacion(Alumno alumno) async {
  final datos = await _enviar(
    http.post(
      Uri.parse('$_raiz/recomendar/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(alumno.toJson()),
    ),
  );
  return Recomendacion.fromJson(datos);
}

// POST pedidos/: el servidor vuelve a calcular la talla, registra el pedido y devuelve el folio.
Future<Pedido> registrarPedido(Alumno alumno) async {
  final datos = await _enviar(
    http.post(
      Uri.parse('$_raiz/pedidos/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(alumno.toJson()),
    ),
  );
  return Pedido.fromJson(datos);
}
```
````

</details>

## 2. Prueba de las herramientas

Hice la misma pregunta corta a los tres modelos para comprobar que respondían:
«¿Qué es un archivo .joblib? Responde en una sola oración.»

| IA | Respondió | Tiempo | Idea de la respuesta |
|---|---|---|---|
| A — `phi4-mini` | Sí | 7 s | Formato para guardar objetos de Python |
| B — `qwen3.5:4b` | Sí | 9 s | Serialización de objetos como modelos entrenados |
| C — `llama3.2:3b` | Sí | 5 s | Formato para guardar y cargar objetos de Python |

## 3. Prompt de auditoría

Pedí hallazgos que se pudieran comprobar. Usé el mismo prompt para las tres, acompañado del paquete de contexto.

````text
Eres revisor de un proyecto universitario (Django + Flutter, monolito, recomendador .joblib).
Solo puedes citar lo que aparece abajo.
Tareas:
1) Lista hallazgos numerados (maximo 8). Cada uno: severidad (alta/media/baja), archivo sospechoso, evidencia copiada del texto, riesgo si es cierto y como lo verificaria un humano en 5 minutos.
2) Separa "hecho con evidencia" de "hipotesis sin evidencia".
3) Senala contradicciones con el enunciado: modelo en el servidor, la app solo consume JSON, sin secretos en el repo.
4) No reescribas el proyecto. No inventes archivos que no se mencionan.
5) Cierra con las 5 comprobaciones manuales mas utiles antes de la demo.
Responde en espanol y breve.
````

El enunciado de ejemplo pide revisar «mismo front web/móvil». Como el Proyecto 1 es solo web, en su lugar pedí
revisar que la app solo consuma JSON.

Se ejecutó con temperatura 0.2 y semilla fija para que las respuestas fueran más estables, con 12 288 tokens de
contexto. En `qwen3.5:4b` desactivé el modo de razonamiento. Tiempos: A 175 s, B 271 s, C 125 s.

Respuesta de la primera IA:

<details>
<summary>IA A — phi4-mini</summary>

````text
1) **Uso de secretos en el repositorio (alta severidad)**: El archivo `settings.py` contiene una clave secreta (`SECRET_KEY`) que se usa para la encriptación. Sin embargo, este archivo no debería estar en el repositorio de producción. Evidencia: Contenido del archivo `settings.py`.

2) **Sin manejo adecuado de errores (media severidad)**: El código no maneja errores de manera adecuada, especialmente en las llamadas HTTP, lo que podría llevar a una mala experiencia del usuario. Evidencia: Fragmento 2 del archivo `recomendador.py` donde se lanza una excepción `SinRecomendacion` sin manejar.

3) **Riesgo de inyección de código (media severidad)**: La función `_leer_alumno` en el archivo `views.py` no valida correctamente los datos entrantes, lo que podría llevar a inyección de código. Evidencia: La falta de validación adecuada de los datos entrantes en la función `_leer_alumno`. Riesgo: Un humano podría inyectar código malicioso a través de los datos entrantes.

4) **Riesgo de seguridad de la aplicación (media severidad)**: La aplicación no utiliza HTTPS, lo que podría exponer datos sensibles durante la transmisión. Evidencia: La URL base en el archivo `servicios/api_uniformes.dart` se establece en `http://127.0.0.1:8000`, lo que sugiere que no se usará HTTPS en producción.

5) **Riesgo de seguridad de la aplicación (media severidad)**: La aplicación no valida la autenticación de los usuarios, lo que podría llevar a accesos no autorizados. Evidencia: No hay middleware o lógica de autenticación en el código proporcionado.

6) **Riesgo de seguridad de la aplicación (media severidad)**: La aplicación no realiza verificación de la identidad del usuario, lo que podría llevar a ataques de tipo man-in-the-middle. Evidencia: La aplicación solo usa HTTP, no HTTPS.

7) **Riesgo de seguridad de la aplicación (media severidad)**: La aplicación no realiza verificación de la integridad de los datos entrantes, lo que podría llevar a inyecciones de código o ataques de tipo SQL. Evidencia: No hay verificación de la integridad de los datos entrantes en la función `_leer_alumno`.

8) **Riesgo de seguridad de la aplicación (media severidad)**: La aplicación no realiza verificación de la validez de los datos entrantes, lo que podría llevar a inyección de código o ataques de tipo desbordamiento de búfer. Evidencia: La función `_leer_alumno` no verifica la longitud o el tipo de los datos entrantes.

"Hecho con evidencia":
- Uso de secretos en el repositorio: Contenido del archivo `settings.py`.
- Sin manejo adecuado de errores: Fragmento 2 del archivo `recomendador.py`.
- Riesgo de inyección de código: La falta de validación adecuada de los datos entrantes en la función `_leer_alumno`.
- Riesgo de seguridad de la aplicación: La aplicación no utiliza HTTPS, lo que se puede ver en el archivo `servicios/api_uniformes.dart`.
- Riesgo de seguridad de la aplicación: La aplicación no realiza verificación de la autenticación de los usuarios, lo que se puede ver en la falta de middleware o lógica de autenticación en el código proporcionado.
- Riesgo de seguridad de la aplicación: La aplicación solo usa HTTP, no HTTPS, lo que se puede ver en el archivo `servicios/api_uniformes.dart`.

"Hipotesis sin evidencia":
- Falta de verificación de la identidad del usuario.
- Falta de verificación de la integridad de los datos entrantes.
- Falta de verificación de la validez de los datos entrantes.
````

</details>

## 4. Segunda opinión

Mandé el mismo prompt y el mismo paquete a otras dos IA.

<details>
<summary>IA B — qwen3.5:4b</summary>

````text
### 1. Lista de Hallazgos (Max 8)

1.  **Severidad:** Alta | **Archivo:** `backend/uniformes/views.py` | **Evidencia:** `@csrf_exempt` en `recomendar` y `crear_pedido`.
    *   **Riesgo:** Vulnerabilidad crítica a ataques CSRF; cualquier sitio web puede manipular peticiones de usuario.
    *   **Verificación humana:** Buscar en el código si hay decorador `@csrf_exempt` o `@allow_csrf`.

2.  **Severidad:** Alta | **Archivo:** `backend/plataforma/settings.py` | **Evidencia:** `SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "solo-para-desarrollo")`.
    *   **Riesgo:** Si el entorno de producción usa la clave por defecto, las sesiones y tokens serán inseguros.
    *   **Verificación humana:** Revisar si la variable `SECRET_KEY` tiene un valor fijo o vacío en lugar de ser una cadena aleatoria segura.

3.  **Severidad:** Media | **Archivo:** `backend/uniformes/views.py` | **Evidencia:** Uso de `json.loads(request.body)` sin validación de tipo ni estructura previa al intento de cálculo.
    *   **Riesgo:** Posible deserialización insegura si el JSON contiene objetos extraños (aunque se valida con `isinstance`, falta validación estricta de tipos numéricos antes de convertir a float).
    *   **Verificación humana:** Inspeccionar la función `_calcular` para ver dónde ocurren las conversiones a `float`.

4.  **Severidad:** Media | **Archivo:** `backend/uniformes/recomendador.py` | **Evidencia:** `@lru_cache(maxsize=1)` en `obtener_recomendador()`.
    *   **Riesgo:** Si el modelo se corrompe o cambia de ruta, la caché persiste indefinidamente impidiendo actualizaciones.
    *   **Verificación humana:** Verificar si existe lógica para limpiar la caché al reiniciar el servidor o cambiar el modelo.

5.  **Severidad:** Baja | **Archivo:** `backend/uniformes/reglas.py` | **Evidencia:** `IMC_MINIMO, IMC_MAXIMO = 10, 45`.
    *   **Riesgo:** El rango de IMC es extremadamente amplio (10 a 45), lo que reduce la utilidad del filtro de datos creíbles.
    *   **Verificación humana:** Comparar los valores con estándares médicos reales o revisar si hay un error de tipeo en el código original.

6.  **Severidad:** Baja | **Archivo:** `backend/uniformes/views.py` | **Evidencia:** `crecimiento not in (0, 1, True, False)`.
    *   **Riesgo:** Aceptación de valores booleanos mixtos (`True`, `False`, `1`, `0`) que podrían causar comportamientos inesperados en lógica posterior.
    *   **Verificación humana:** Revisar la conversión `int(crecimiento)` y cómo se usa en otras partes del código.

7.  **Severidad:** Baja | **Archivo:** `backend/uniformes/views.py` | **Evidencia:** `nombre_alumno=str(cuerpo.get("nombre_alumno") or "")[:80]`.
    *   **Riesgo:** Truncamiento de nombre a 80 caracteres sin manejo explícito de strings vacíos o inyectados.
    *   **Verificación humana:** Verificar la longitud máxima permitida en el modelo de datos `pedidos`.

8.  **Severidad:** Baja | **Archivo:** `backend/uniformes/views.py` | **Evidencia:** Uso de `str(error)` para codificar errores personalizados (`SinRecomendacion`).
    *   **Riesgo:** Exposición de mensajes de error detallados en la respuesta JSON.
    *   **Verificación humana:** Revisar si los mensajes devueltos revelan información interna del sistema.

---

### 2. Clasificación: Hechos vs. Hipótesis

**Hechos con evidencia (Código explícito):**
*   El backend es un monolito Django que expone JSON y la app Flutter solo consume esa API.
*   La recomendación se calcula en el servidor (`POST /uniformes/recomendar/`) sin registrar nada ni dar folio.
*   El registro del pedido ocurre en una segunda petición (`POST /uniformes/pedidos/`) que vuelve a calcular en el servidor.
*   Se utilizan dos terminales: `runserver` (puerto 8000) y `flutter run` (puerto 5000).
*   El modelo se carga desde `.joblib` usando `joblib.load`.
*   Las reglas de negocio (edades, IMC, tallas por nivel) están en `reglas.py`.
*   No hay secretos en el repositorio (se usan variables de entorno con valores por defecto).

**Hipótesis sin evidencia (No mencionadas en el texto):**
*   Que el modelo `.joblib` fue entrenado con un dataset específico y no se muestra su estructura interna.
*   Que la app Flutter tiene una interfaz gráfica completa para ingresar datos, ya que solo se menciona la lógica de llamadas API.
*   Que los errores 400, 422 o 409 son manejados específicamente por el frontend de alguna manera particular no descrita.

---

### 3. Contradicciones con el enunciado

1.  **Modelo en el servidor:** El enunciado dice "recomendador .joblib", pero el código muestra que la predicción se realiza en `backend/uniformes/recomendador.py` dentro de Django, no en la app Flutter ni en un servicio externo independiente.
2.  **App solo consume JSON:** El enunciado afirma esto, y el código lo confirma: Flutter llama a endpoints REST (`http.post`) y recibe objetos serializados (`Recomendacion.fromJson`). No hay llamadas directas al modelo o base de datos desde Flutter.
3.  **Sin secretos en el repo:** El enunciado indica "sin secretos", y el código refleja esto usando `os.environ.get` con un valor por defecto ("solo-para-desarrollo") que se debe cambiar, pero no está hardcodeado como una clave secreta fija en el archivo de configuración.

---

### 4. Comprobaciones manuales antes de la demo

1.  **Validación de CSRF:** Intentar enviar una petición POST a `/uniformes/recomendar/` desde un script o herramienta externa que no sea la app Flutter (simulando un ataque) para confirmar que funciona sin token CSRF.
2.  **Clave Secreta:** Ejecutar `python manage.py shell` y verificar el valor de `SECRET_KEY`. Si es "solo-para-desarrollo", debe ser cambiado inmediatamente.
3.  **Actualización del Modelo:** Reiniciar el servidor (`Ctrl+C`, `runserver`) y cargar un nuevo modelo (simulado o real) para ver si la caché `@lru_cache` impide que se use el nuevo archivo `.joblib`.
4.  **Cálculo Duplicado:** Ejecutar dos peticiones consecutivas: una a `/uniformes/recomendar/` y otra a `/uniformes/pedidos/` con los mismos datos, verificando que ambas devuelvan la misma talla calculada independientemente.
5.  **Validación de Datos:** Enviar un JSON malformado o con campos faltantes (ej. sin `estatura_cm`) a ver si el servidor devuelve el error correcto (400) en lugar de procesar los datos.
````

</details>

<details>
<summary>IA C — llama3.2:3b</summary>

````text
**Hallazgos**

1. **Severidad**: Alta, archivo sospechoso. La API utiliza un modelo .joblib en el servidor, lo que puede generar preocupaciones de seguridad.
2. **Archivo sospechoso**: La API utiliza un modelo .joblib en el servidor, lo que puede generar preocupaciones de seguridad.
3. **Evidencia copiada del texto**: No se ha encontrado evidencia de copia de texto en el código.
4. **Riesgo si es cierto**: Alto. La API utiliza un modelo .joblib en el servidor, lo que puede generar riesgos de seguridad si no se maneja adecuadamente.
5. **Cómo lo verificaria un humano en 5 minutos**: Verificar la configuración del modelo .joblib, asegurarse de que se esté utilizando correctamente y que se estén utilizando las claves adecuadas.

**Separación de "hecho con evidencia" y "hipotesis sin evidencia"**

* **Hecho con evidencia**:
 + La API utiliza un modelo .joblib en el servidor.
 + La API utiliza un modelo .joblib en el servidor.
* **Hipotesis sin evidencia**:
 + La API utiliza un modelo .joblib en el servidor (no se ha verificado si se está utilizando correctamente).
 + La API utiliza un modelo .joblib en el servidor (no se ha verificado si se está utilizando correctamente).

**Contradicciones con el enunciado**

* El enunciado establece que la API utiliza un modelo .joblib en el servidor, pero no se menciona que se esté utilizando correctamente.
* El enunciado establece que la API utiliza un modelo .joblib en el servidor, pero no se menciona que se estén utilizando las claves adecuadas.

**Comprobaciones manuales más útiles antes de la demo**

1. Verificar la configuración del modelo .joblib y asegurarse de que se esté utilizando correctamente.
2. Verificar que se estén utilizando las claves adecuadas.
3. Verificar que la API esté funcionando correctamente y que se estén devolviendo los datos esperados.
4. Verificar que la API esté utilizando el modelo .joblib de manera segura y eficiente.
5. Verificar que la API esté utilizando las reglas de negocio de manera adecuada.
````

</details>

### Hallazgos comparados y revisados en el código

Cada hallazgo se comprobó en el código o con una petición real al servidor (ver el apartado 5).

| Hallazgo | A | B | C | ¿Es cierto? | Qué haré |
|---|---|---|---|---|---|
| `SECRET_KEY` con valor de desarrollo por defecto | sí | sí | no | **Sí.** `check --deploy` avisa (W009). A además dice que `settings.py` no debería estar en el repositorio, y eso es falso | Definir `DJANGO_SECRET_KEY` al desplegar |
| `@csrf_exempt` permite ataques CSRF | no | sí | no | **En parte.** El servidor acepta POST sin token y desde otro origen, pero no hay sesiones ni cookies que robar; lo peor es registrar pedidos basura (H3) | Exigir `application/json` |
| `_leer_alumno` y `json.loads` no validan: «inyección de código» | sí | sí | no | **No.** Listas, objetos, `NaN`, 10^400, cuerpo no UTF-8 y JSON anidado dan 400; el SQL se guarda como texto | Nada |
| Falta manejo de errores: `SinRecomendacion` sin atrapar | sí | no | no | **No.** `_calcular` la atrapa y responde 409 o 422 | Nada |
| No usa HTTPS | sí | no | no | **En parte.** Corre en `http://127.0.0.1`; solo importa si se publica | Pendiente para un despliegue real |
| No hay autenticación | sí | no | no | **En parte.** No hay cuentas por diseño; el costo real es que con el folio se ve el pedido (H2) | Ver H2 |
| `lru_cache` deja el modelo guardado y no se actualiza | no | sí | no | **No.** Guarda el modelo cargado a propósito y no guarda errores: la primera carga falló y la segunda funcionó. Para cambiar el modelo basta reiniciar | Nada |
| Rango de IMC (10 a 45) demasiado amplio | no | sí | no | **Es una opinión.** Sirve para atrapar errores de captura; solo rechazó 9 de 6 000 alumnos de prueba | Nada |
| `crecimiento` acepta booleanos mezclados | no | sí | no | **No.** Se convierte con `int()` y cualquier otro valor da 400 | Nada |
| `nombre_alumno` se trunca a 80 caracteres | no | sí | no | **Es intencional.** El modelo tiene `max_length=80`; con 5 000 caracteres se guardaron 80 | Nada |
| Los mensajes de error son muy detallados | no | sí | no | **En parte.** Explican qué dato falló y no revelan secretos; la página de depuración sí revela rutas (H1) | Ver H1 |
| Tener el `.joblib` en el servidor es un riesgo de seguridad | no | no | sí | **No.** El enunciado pide el modelo en el servidor | Nada |

### Comparación entre las IA

| IA | Qué hizo bien | Dónde falló |
|---|---|---|
| A — `phi4-mini` | Señaló la clave de desarrollo y la falta de HTTPS, que sí son ciertas | Repitió casi igual los hallazgos 4 a 8, inventó riesgos de «inyección de código» y «desbordamiento de búfer», y dijo que `settings.py` no debería estar en el repositorio |
| B — `qwen3.5:4b` | Citó el código exacto, fue la única que señaló `@csrf_exempt` y propuso comprobaciones útiles (probar un POST sin token, revisar la clave) | Marcó como crítico algo que sin sesiones es menor, y dos hallazgos (`json.loads` y la caché) son falsos |
| C — `llama3.2:3b` | Casi nada: no citó código | Repitió que tener el `.joblib` en el servidor es un riesgo, que es justo lo que pide el enunciado, y tomó las instrucciones del prompt como hallazgos |

Que varias IA repitan algo no lo vuelve cierto: A y B hablaron de «validación insuficiente» y no se confirmó.

## 5. Análisis del resultado

Las herramientas están en [Herramientas](#herramientas), y lo que les pasé y omití, en el [paquete de
contexto](#1-paquete-de-contexto). Los hallazgos de abajo salen de leer el código y de hacer peticiones reales al
servidor corriendo, no de lo que dijeron los modelos.

### Hallazgos verificados

| # | Severidad | Hallazgo | Cómo comprobarlo | Estado |
|---|---|---|---|---|
| H1 | Media | El modo de depuración está activo por defecto: una ruta inexistente muestra la página de Django con la lista de rutas | `GET /uniformes/noexiste/`; `check --deploy` avisa (W018) | Se queda en desarrollo |
| H2 | Baja | Con solo el folio se ven el nombre y las medidas del alumno; hay 16^8 folios y no hay límite de peticiones (60 consultas en 1 s sin bloqueo) | `GET /uniformes/pedidos/<folio>/` | Queda anotado |
| H3 | Baja | Un POST con `Content-Type: text/plain` desde otro origen se acepta y registra el pedido (201), porque la vista lee el cuerpo sin revisar el tipo | `curl -H "Content-Type: text/plain" -H "Origin: http://ejemplo.invalid" -d '{...}' .../pedidos/` | Queda anotado |
| H4 | Baja | Un cuerpo de más de 2.5 MB responde 400 con una página HTML de depuración, no con JSON | `POST` con un JSON de 3 MB | Queda anotado |
| H5 | Baja | La clave de desarrollo se usa si no se define otra | `check --deploy` (W009) | Se queda en desarrollo |

Los tres hallazgos de la primera ronda (cuerpo que no es UTF-8, JSON muy anidado y número gigantesco) siguen
corregidos: los tres responden 400 con JSON, y ahora tienen pruebas automáticas. De los cinco de arriba, solo H5 lo
señalaron las IA; H3 lo insinuó B con otro nombre.

### Lo que sí funcionó

| Prueba | Resultado |
|---|---|
| `recomendar/` con el suéter de primaria (talla 12 agotada) | 200, talla 14, **sin folio ni pedido registrado** |
| `pedidos/` con los mismos datos | 201, misma talla y un folio nuevo |
| Origen externo (CORS) | No recibe `Access-Control-Allow-Origin`; `localhost:5000` sí |
| `Host` no permitido | 400 |
| SQL en la búsqueda o en el nivel (`'; DROP TABLE ...`) | Sin resultados y las prendas siguen intactas |
| Listas, objetos, `NaN`, 10^400 o `prenda_id` enorme en los datos | 400 con mensaje |
| `nombre_alumno` de 5 000 caracteres | Se guardan 80 |

### Falsos positivos

1. **«`SinRecomendacion` se lanza sin manejar» (A).** En `views.py`, `_calcular` la atrapa
   (`except SinRecomendacion as error`) y responde con `error.codigo` (409 o 422). Está probado.
2. **«`_leer_alumno` y `json.loads` no validan» (A y B).** `_leer_alumno` convierte a número, revisa los rangos y
   los valores permitidos de `genero`, `ajuste` y `crecimiento`; `_calcular` atrapa `ValueError` y
   `RecursionError`. Las peticiones con listas, `NaN` y 10^400 dieron 400.
3. **«`lru_cache` deja guardado el error o el modelo viejo» (B).** Probé forzando que `joblib.load` fallara una vez: la
   primera llamada falló, la segunda cargó el modelo, y la tercera reutilizó el mismo objeto.
4. **«El `.joblib` en el servidor es un riesgo» (C).** El enunciado pide justo eso: el modelo y las reglas viven en el
   servidor y la app solo recibe JSON.
5. **«`crecimiento` acepta valores mezclados» (B).** `_leer_alumno` solo admite 0, 1, `true` y `false` (y sus equivalentes numéricos) y lo
   convierte con `int()`; un 2 da 400.

### Cambios hechos

En esta ronda **no cambié el código del proyecto**. Los cinco hallazgos nuevos son de configuración de desarrollo o de
seguridad que solo importa al publicar: el servidor corre en mi computadora con datos de prueba, y cada cambio habría
que volver a probarlo y publicarlo. Con modelos pequeños como estos, que dieron tantos falsos positivos, prefiero no
mover código que ya funciona por lo que dijeron; lo que sí tiene sentido es dejarlo anotado. Los cambios de la ronda
anterior (los tres 400 por entradas inválidas) ya están en el commit `674a160`, junto con sus pruebas.

### Qué quedó pendiente y por qué

| Pendiente | Hallazgo | Por qué sigue abierto |
|---|---|---|
| Apagar `DEBUG` por defecto y definir una clave propia con `DJANGO_DEBUG` y `DJANGO_SECRET_KEY` | H1, H5 | Se usa mientras desarrollo; solo hace falta cuando se publique de verdad |
| Pedir `Content-Type: application/json` en `recomendar/` y `pedidos/` | H3 | Solo permite registrar pedidos de prueba en un servidor local y sin sesiones; no hay nada que robar |
| Limitar las consultas por folio o devolver menos datos | H2 | Los nombres y medidas de la base son de prueba; importaría con alumnos reales |
| Responder JSON cuando el cuerpo es demasiado grande | H4 | La app solo manda formularios chicos; solo lo vería quien mande basura a propósito |

Todos se resuelven en la configuración o en unas pocas líneas de `views.py`, y conviene hacerlo antes de un
despliegue real.

## 6. Cierre antes de la demo

| Comprobación | Estado |
|---|---|
| Copia limpia del repositorio: `migrate` y `cargar_catalogo` | Funcionan (18 prendas) |
| Pruebas del servidor | 93 pasan |
| `flutter analyze` y `flutter test` | Sin problemas y 30 pruebas pasan |
| Reentrenar el modelo | Da el mismo archivo, con 88.3 % de exactitud |
| Recorrer la app en el navegador | Hecho; las capturas están en `capturas/` |
| `check --deploy` | 6 avisos, todos de despliegue (HTTPS, clave, depuración) |
| APK | No aplica: el Proyecto 1 es solo web |

## Conclusión

La más útil otra vez fue `qwen3.5:4b`, porque citó el código y propuso comprobaciones. Aun así, ninguna de las tres
encontró los problemas más concretos (H1 a H4): aparecieron al hacer peticiones al servidor corriendo. `phi4-mini`
repitió el mismo hallazgo varias veces y `llama3.2:3b` casi no dijo nada útil.

No les daría confianza total. Muchos hallazgos eran falsos, opiniones o demasiado generales, así que sirven como una lista
de cosas por revisar y la comprobación la tiene que hacer una persona. Por eso decidí qué hacer con cada punto yo mismo:
lo que no es un error real del flujo (recomendar, registrar y consultar) se queda anotado y no se toca.
