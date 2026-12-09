# Proyecto 1 — Uniformes escolares (22121275)

Recomendador de **talla de uniforme**: Django + SQLite (API) y app Flutter (web).

## Estructura

```
proyecto1-uniformes/
  README.md, ANALISIS_PATRONES.md, requirements.txt
  backend/         servidor Django: manage.py, db.sqlite3, plataforma/ (configuración) y uniformes/ (la app)
  entrenamiento/   scripts para generar el dataset, entrenar los 3 modelos y compararlos; datos en datos/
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

`backend/db.sqlite3` ya trae el catálogo de prueba y el pedido `E4B19AD1` de las capturas, así que
`migrate` y `cargar_catalogo` no cambian nada. Con una base nueva, `cargar_catalogo` crea el catálogo.

## Pruebas automáticas

**Servidor (95 pruebas).** Con el entorno activado, desde `backend/`:

```powershell
python manage.py test
```

| Archivo (`backend/uniformes/tests/`) | Qué prueba |
|---|---|
| `test_reglas.py` | Reglas del negocio: edades y medidas, tallas agotadas o no fabricadas, cuándo se sube y cuándo se baja una talla |
| `test_recomendador.py` | La corrección de las reglas con un modelo falso (resultado predecible) y con los tres `.joblib` reales |
| `test_api.py` | Catálogo y búsqueda sin acentos, `recomendar/` (solo calcula) y `pedidos/` (registra y da el folio), las entradas mal armadas en las dos rutas (siempre 400, nunca 500), el campo `modelo` y CORS |

**App Flutter (33 pruebas).** Desde `app/`:

```powershell
flutter test
```

| Archivo (`app/test/`) | Qué prueba |
|---|---|
| `modelos_test.dart` | `fromJson` y `toJson` de prendas, pedidos y alumno, incluido el modelo elegido |
| `api_test.dart` | El servicio HTTP con un cliente falso: `recomendar/`, `pedidos/` y mensajes de error |
| `resultado_test.dart` | La pantalla de resultado (pedido ya registrado, recomendación sin registrar, el botón «Registrar pedido» y el modelo usado) y el comprobante que aparece al registrar |

Las pruebas del servidor usan una base de datos temporal, así que no tocan `db.sqlite3`.

**GitHub Actions.** `.github/workflows/proyecto1-uniformes.yml` (en la raíz del repositorio) corre lo
mismo en cada `push` que toque esta carpeta: revisa que las migraciones estén al día, las pruebas del
servidor, `flutter analyze`, `flutter test` y `flutter build web` (la web queda como artefacto
descargable). También se puede lanzar a mano desde **Actions → Run workflow**.

## Regenerar dataset y modelos

```powershell
python entrenamiento/generar_dataset.py
python entrenamiento/entrenar_modelos.py    # árbol, bosque y red -> backend/uniformes/modelo/
python entrenamiento/comparar_modelos.py    # opcional: tabla, recall por talla y matriz de confusión
```

Los dos scripts toman los datos, el 80/20 y los hiperparámetros de `entrenamiento/modelos.py`, así que
se compara exactamente lo que carga la API. `comparar_modelos.py` no guarda modelos: escribe
`entrenamiento/datos/comparacion_modelos.txt` (ver `ANALISIS_PATRONES.md`).

| Clave | Modelo | Archivo |
|---|---|---|
| `arbol` (predeterminado) | Árbol de decisión | `modelo_tallas.joblib` (23 KB) |
| `bosque` | Random Forest, 100 árboles | `modelo_bosque.joblib` (5.2 MB) |
| `red` | Red neuronal MLP (64, 32) | `modelo_red.joblib` (108 KB) |

## Endpoints (`http://127.0.0.1:8000/uniformes/`)

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `estado/` | Salud del servicio |
| GET | `modelos/` | Los modelos que acepta el campo `modelo` (`arbol`, `bosque`, `red`) |
| GET | `catalogo/?q=&nivel=` | Lista y búsqueda de prendas |
| GET | `catalogo/<id>/` | Detalle con existencias por talla |
| POST | `recomendar/` | Modelo + reglas: devuelve la talla recomendada; **no** registra nada ni da folio |
| POST | `pedidos/` | Vuelve a calcular en el servidor, registra el pedido y devuelve el folio |
| GET | `pedidos/<folio>/` | Consulta un pedido por folio |

Cuerpo de `POST recomendar/` y de `POST pedidos/`: `prenda_id`, `nombre_alumno` (opcional), `estatura_cm`,
`peso_kg`, `edad_anios`, `genero` (nino/nina), `ajuste` (ajustado/normal/holgado),
`crecimiento` (0/1) y `modelo` (opcional: `arbol`, `bosque` o `red`; si no viene, `arbol`; otro valor da 400).
El nivel se toma de la prenda. La respuesta dice qué `modelo` se usó y el pedido lo guarda.

## Reglas del negocio (`backend/uniformes/reglas.py`)

1. La edad debe corresponder al nivel de la prenda: de 2 a 7 años en preescolar, de 5 a 14 en primaria,
   de 11 a 25 en secundaria y de 14 a 25 en preparatoria, porque hay alumnos que se inscriben o regresan
   tarde (si no, 422).
2. Estatura y peso deben ser creíbles: índice de masa corporal entre 10 y 45 (si no, 422).
3. Si la talla preferida no se puede vender, se prueba una arriba; solo se baja si no se pidió
   crecimiento ni ajuste holgado.
4. Nunca se ofrece una talla a más de una de distancia. Si la talla del modelo es mayor que la mayor
   que se fabrica para el nivel, no se baja a una más chica. Si no hay una adecuada: 409 «no hay una
   talla adecuada» y se manda a consultar en tienda. Nunca se sugiere el uniforme de otro nivel.
5. Toda corrección se explica en `motivo`.

Antes de las reglas, `views.py` revisa que cada dato esté en un rango posible (estatura de 60 a 220 cm,
peso de 8 a 200 kg, edad de 2 a 25 años); fuera de ahí es una entrada mal armada y responde **400**.
Por eso 20 años en primaria da 422 (regla 1), pero 40 años da 400 sin llegar a las reglas.

## Caso en que las reglas corrigen al modelo

Suéter de primaria (talla 12 agotada en los datos de prueba), niña de 138 cm, 34 kg,
9.5 años, ajuste normal, con crecimiento: el árbol prefiere la **12** (94 %), está agotada y las
reglas eligen la **14**, una talla arriba, porque se pidió espacio para crecer
(`corregida_por_reglas: true`).

Con el servidor encendido (el suéter de primaria es la prenda `10` del catálogo de prueba):

```powershell
curl.exe -s -X POST http://127.0.0.1:8000/uniformes/recomendar/ -H "Content-Type: application/json" -d '{\"prenda_id\":10,\"estatura_cm\":138,\"peso_kg\":34,\"edad_anios\":9.5,\"genero\":\"nina\",\"ajuste\":\"normal\",\"crecimiento\":1}'
```

Respuesta real (sin `prenda` ni `alumno`, que solo repiten la entrada):

```json
{
  "modelo": "arbol",
  "talla": "14",
  "confianza": 0.0,
  "preferida_por_modelo": "12",
  "corregida_por_reglas": true,
  "motivo": "el modelo prefería la talla 12 (94%), pero la talla 12 está agotada; las reglas de la tienda eligieron la 14, una talla arriba",
  "ranking": [
    {"talla": "12", "confianza": 0.9429},
    {"talla": "10", "confianza": 0.0571}
  ],
  "descartadas": [
    {"talla": "12", "confianza": 0.9429, "razon": "la talla 12 está agotada"}
  ]
}
```

La 14 tiene 0 % porque la eligió la regla, no el árbol. Con `"modelo": "bosque"` o `"red"` pasa lo
mismo: los dos prefieren la 12 (92 % y 96 %) y las reglas dan la 14. Lo comprueban las pruebas
`test_los_tres_modelos_responden_y_las_reglas_corrigen_igual` y `test_el_caso_estrella_se_corrige_con_los_tres`.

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
`--dart-define` para la URL base. Los modelos y las reglas viven en el servidor: la app solo manda la
clave del modelo elegido.

Si solo quieres abrir la app (con el servidor encendido):

```powershell
cd app
flutter pub get
flutter run -d chrome --web-port 5000                          # backend en http://127.0.0.1:8000
flutter run -d chrome --web-port 5000 --dart-define=URL_BASE=http://127.0.0.1:8000   # URL base configurable
```

Flujo: catálogo (búsqueda y filtro por nivel) → detalle con existencias → formulario del alumno →
sección «Modelo de IA» (árbol, Random Forest o red; el árbol viene elegido) → «Ver recomendación» (modelo usado, confianza, corrección por reglas, ranking de tallas y «Cómo se decidió») →
«Registrar pedido» → comprobante «Pedido registrado» (folio, resumen corto y botón «Cómo se decidió»).
Todas las pantallas tienen botón para volver al inicio.
El ícono de recibo del catálogo consulta un pedido por folio.

CORS: `backend/uniformes/cors.py` acepta solo orígenes `localhost` / `127.0.0.1` para que Flutter web
(otro puerto) pueda llamar a la API.

