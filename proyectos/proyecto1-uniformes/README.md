# Proyecto 1 — Uniformes escolares (22121275)

Recomendador de **talla de uniforme**: Django + SQLite (API) y app Flutter (web).

## Estructura

```
proyecto1-uniformes/
  README.md, ANALISIS_PATRONES.md, requirements.txt
  backend/         servidor Django: manage.py, db.sqlite3, plataforma/ (configuración) y uniformes/ (la app)
  entrenamiento/   scripts para generar el dataset y entrenar el modelo, con sus datos en datos/
  app/             app Flutter (web)
  capturas/        capturas del flujo y evidencia de la API
```

Las pruebas están en `backend/uniformes/tests/` y `app/test/`.

## Instalación (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd backend
python manage.py migrate
python manage.py cargar_catalogo
python manage.py runserver
```

## Pruebas automáticas

**Servidor (93 pruebas).** Con el entorno activado, desde `backend/`:

```powershell
python manage.py test
```

| Archivo (`backend/uniformes/tests/`) | Qué prueba |
|---|---|
| `test_reglas.py` | Reglas del negocio: edades y medidas, tallas agotadas o no fabricadas, cuándo se sube y cuándo se baja una talla |
| `test_recomendador.py` | La corrección de las reglas con un modelo falso (resultado predecible) y con el `.joblib` real |
| `test_api.py` | Catálogo y búsqueda sin acentos, `recomendar/` (solo calcula) y `pedidos/` (registra y da el folio), las entradas mal armadas en las dos rutas (siempre 400, nunca 500) y CORS |

**App Flutter (30 pruebas).** Desde `app/`:

```powershell
flutter test
```

| Archivo (`app/test/`) | Qué prueba |
|---|---|
| `modelos_test.dart` | `fromJson` y `toJson` de prendas, pedidos y alumno |
| `api_test.dart` | El servicio HTTP con un cliente falso: `recomendar/`, `pedidos/` y mensajes de error |
| `resultado_test.dart` | La pantalla de resultado: pedido ya registrado, recomendación sin registrar y el botón «Registrar pedido» |

Las pruebas del servidor usan una base de datos temporal, así que no tocan `db.sqlite3`.

## Regenerar dataset y modelo

```powershell
python entrenamiento/generar_dataset.py
python entrenamiento/entrenar_arbol.py
```

## Endpoints (`http://127.0.0.1:8000/uniformes/`)

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `estado/` | Salud del servicio |
| GET | `catalogo/?q=&nivel=` | Lista y búsqueda de prendas |
| GET | `catalogo/<id>/` | Detalle con existencias por talla |
| POST | `recomendar/` | Modelo + reglas: devuelve la talla recomendada; **no** registra nada ni da folio |
| POST | `pedidos/` | Vuelve a calcular en el servidor, registra el pedido y devuelve el folio |
| GET | `pedidos/<folio>/` | Consulta un pedido por folio |

Cuerpo de `POST recomendar/` y de `POST pedidos/`: `prenda_id`, `nombre_alumno` (opcional), `estatura_cm`,
`peso_kg`, `edad_anios`, `genero` (nino/nina), `ajuste` (ajustado/normal/holgado),
`crecimiento` (0/1). El nivel se toma de la prenda.

## Reglas del negocio (`backend/uniformes/reglas.py`)

1. La edad debe corresponder al nivel de la prenda: de 2 a 7 años en preescolar, de 5 a 14 en primaria
   y hasta los 25 años en secundaria y preparatoria, porque hay alumnos que se inscriben o regresan
   tarde (si no, 422).
2. Estatura y peso deben ser creíbles: índice de masa corporal entre 10 y 45 (si no, 422).
3. Si la talla preferida no se puede vender, se prueba una arriba; solo se baja si no se pidió
   crecimiento ni ajuste holgado.
4. Nunca se ofrece una talla a más de una de distancia. Si la talla del modelo es mayor que la mayor
   que se fabrica para el nivel, no se baja a una más chica. Si no hay una adecuada: 409 «no hay una
   talla adecuada» y se manda a consultar en tienda. Nunca se sugiere el uniforme de otro nivel.
5. Toda corrección se explica en `motivo`.

## Caso en que las reglas corrigen al modelo

Suéter de primaria (talla 12 agotada en los datos de prueba), niña de 138 cm, 34 kg,
9.5 años, ajuste normal, con crecimiento: el árbol prefiere la **12** (94 %), está agotada y las
reglas eligen la **14**, una talla arriba, porque se pidió espacio para crecer
(`corregida_por_reglas: true`).

## Cómo correrlo

Se necesitan **dos terminales**: una para el servidor y otra para la app.

1. **Servidor**, con el entorno activado y desde `backend/`. La API queda en `http://127.0.0.1:8000/uniformes/`:

```powershell
python manage.py runserver
```

2. **App**, desde `app/`. Flutter abre Chrome en `http://localhost:5000`:

```powershell
flutter pub get
flutter run -d chrome --web-port 5000
```

El servidor solo entrega JSON; la pantalla la abre Flutter.

## App Flutter (`app/`)

Solo usa `http`, `StatefulWidget`/`setState`, `Navigator.push`, modelos con `fromJson` y
`--dart-define` para la URL base. El modelo y las reglas viven en el servidor.

Si solo quieres abrir la app (con el servidor encendido):

```powershell
cd app
flutter pub get
flutter run -d chrome --web-port 5000                          # backend en http://127.0.0.1:8000
flutter run -d chrome --web-port 5000 --dart-define=URL_BASE=http://127.0.0.1:8000   # URL base configurable
```

Flujo: catálogo (búsqueda y filtro por nivel) → detalle con existencias → formulario del alumno →
«Ver recomendación» (confianza, corrección por reglas, ranking de tallas y «Cómo se decidió») →
«Registrar pedido» → folio.
Todas las pantallas tienen botón para volver al inicio.
El ícono de recibo del catálogo consulta un pedido por folio.

CORS: `backend/uniformes/cors.py` acepta solo orígenes `localhost` / `127.0.0.1` para que Flutter web
(otro puerto) pueda llamar a la API.

