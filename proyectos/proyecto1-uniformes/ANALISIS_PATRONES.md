# Proyecto 1 — Análisis de patrones (web y móvil)

**Enrique Martinez — 22121275** · Dominio #14, uniformes escolares: el recomendador decide la **talla** del uniforme.

## 1. Servidor (Django, API JSON)

| Patrón | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Strategy** | `backend/uniformes/recomendador.py`. `RecomendadorIA` es la interfaz, con un solo método: `sugerir(alumno, agotadas)`. `RecomendadorModelo` la implementa y recibe la clave del modelo (`arbol`, `bosque` o `red`), con la que carga su `.joblib`. En términos del patrón, el contexto es `RecomendadorModelo` y las estrategias son los tres modelos de scikit-learn (árbol, bosque y red): los tres responden a `predict_proba`, así que el mismo código sirve con cualquiera, y en cada petición se usa el que pidió la app. Las pruebas ponen un modelo falso en su lugar | Que la vista importe scikit-learn o tenga un `if` por algoritmo: `views.py` solo llama a `obtener_recomendador(clave).sugerir(...)` |
| **Adapter** | `RecomendadorModelo.sugerir` convierte lo que devuelve scikit-learn (un arreglo de probabilidades en el orden de `classes_`) en una `Sugerencia` con talla, confianza, ranking y motivo. Después, `views._recomendacion_a_dict` y `views._pedido_a_dict` convierten la `Sugerencia` o el `Pedido` guardado en el JSON de la API | Que el cliente reciba arreglos de NumPy o las columnas de la base, y que un cambio en la base cambie la API |
| **Repository** | `backend/uniformes/repositorio.py`: `RepositorioCatalogo` (listar, obtener, existencias y tallas agotadas) y `RepositorioPedidos` (crear y buscar por folio). Las vistas nunca usan `Prenda.objects` ni `Pedido.objects` | Consultas del ORM repartidas en las vistas; además, la búsqueda sin acentos vive en un solo lugar |
| **Front Controller** | Toda petición entra por el despachador de URLs de Django: `plataforma/urls.py` manda lo que empieza con `uniformes/` a `uniformes/urls.py`, que elige la vista. El middleware `uniformes/cors.py` revisa todas las peticiones y respuestas | Que cada vista resuelva por su cuenta la ruta y los encabezados CORS |
| **Facade** (ligera) | `views._calcular` hace los pasos en orden: leer el JSON, buscar la prenda, validar los rangos, elegir el modelo y pedir la sugerencia (modelo + reglas). La usan `recomendar` y `crear_pedido`; esta última además guarda el pedido | Que la app haga varias llamadas o conozca esos pasos: manda un solo `POST` |
| **MVC** (MTV en Django) | Modelo: `models.py` (`Prenda`, `Existencia`, `Pedido`). Controlador: `views.py`. Vista: la app Flutter, porque Django no genera páginas HTML, solo JSON | Mezclar datos, negocio y presentación |
| **Carga única** | `obtener_recomendador` guarda cada modelo en caché (`lru_cache`), así que cada `.joblib` se lee una sola vez mientras corre el servidor. `plataforma/wsgi.py` carga el árbol al arrancar | Leer el archivo del modelo en cada petición |

**Reglas del negocio** (`backend/uniformes/reglas.py`). Están separadas del modelo: el modelo propone y las
reglas deciden. Actúan en dos momentos:

- **Antes del modelo**, `razon_rechazo` rechaza una edad que no corresponde al nivel o una estatura y un
  peso que no son creíbles (422).
- **Después del modelo**, `razon_descarte` revisa que la talla preferida se fabrique para el nivel y que
  haya existencias. Si no, `alternativas` propone la talla de arriba, y la de abajo solo si no se pidió
  ajuste holgado ni espacio para crecer. Si ninguna sirve, responde 409 y manda a consultar en tienda.

Como las reglas no están dentro del modelo, se pueden agregar o cambiar sin reentrenar.

## 2. Cliente (Flutter) — `app/lib/`

| Patrón o idea | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Capas** | `modelos/` (clases con `fromJson`; `Alumno` también tiene `toJson`), `servicios/api_uniformes.dart` (el único archivo que usa `http`; convierte los fallos de red en `ErrorApi`) y `pantallas/` | Que cada pantalla arme URLs, lea JSON y maneje los errores de red a su manera |
| **Cliente delgado** | La app no calcula tallas: `resultado_recomendacion.dart` muestra lo que respondió el servidor. «Ver recomendación» llama a `recomendar/`, que no guarda nada, y «Registrar pedido» llama a `pedidos/`, que vuelve a calcular en el servidor en lugar de confiar en lo que mostró la app | Tener el modelo y las reglas en dos lugares y que se desincronicen |
| **Navegación en pila** | `Navigator.push` para avanzar: catálogo → detalle → formulario → resultado. Al registrar, `pushReplacement` cambia el resultado por el comprobante (`pantallas/pedido_registrado.dart`), así que la flecha de regresar no vuelve al resultado ya registrado. `irAlInicio` (`widgets/navegacion.dart`) vuelve al catálogo con `popUntil` | Una sola pantalla con todo. La pantalla de resultado también sirve para ver un pedido ya registrado: desde «Consultar folio» o desde «Cómo se decidió» |
| **Estado local** | `StatefulWidget` + `setState` en cada pantalla (`_cargando`, `_error`, `_registrando`...) | Una biblioteca de estado (BLoC, Riverpod) sin necesidad: los datos que importan (catálogo y pedidos) viven en el servidor |
| **Composición** | `widgets/`: `estados.dart` (`VistaCargando`, `VistaError`, `VistaVacia`), `ranking.dart` (`RankingTallas`, `ProcesoDecision`), `comunes.dart` (`Seccion`, `FilaDato`, `TallasDisponibles`) y `navegacion.dart` (`BotonInicio`) | Repetir en cada pantalla la carga, el error de red, el ranking y las tarjetas |
| **Tema único** | Los colores de la marca (`azulUniforme` y `ambarUniforme`) están en `widgets/comunes.dart`, y `tema.dart` arma con ellos el tema de Material: barra superior, tarjetas, botones y campos | Colores y estilos repetidos en cada pantalla: cambiar la paleta es cambiar esos dos archivos |

Los rangos de estatura (60 a 220 cm), peso (8 a 200 kg) y edad (2 a 25 años) se validan en la app y en
`views.py`: la app avisa antes de enviar, pero **el servidor es la autoridad**. La regla de edad por
nivel solo está en el servidor.

## 3. Frente al ejemplo de clase

El ejemplo elegía el **medio de transporte** de un paquete (moto, bicicleta, camioneta o dron) según
datos como distancia, peso, clima, tráfico y hora. Mi sistema elige la **talla de uniforme** (4, 6, 8,
10, 12, 14, 16, CH, M o G) según estatura, peso, edad, género, nivel, ajuste y espacio para crecer. El
flujo es el mismo: dataset sintético, modelo entrenado, `.joblib`, reglas, API y folio. Cambian las
reglas: en vez de «el dron no vuela de noche», dicen «esa talla no se fabrica para primaria», «está
agotada» o «esa edad no corresponde al nivel».

**Caso en que las reglas corrigen al modelo** (el mismo del README y de las capturas). Suéter de
primaria, niña de 138 cm, 34 kg, 9.5 años, con espacio para crecer. El árbol prefiere la **12** (94 %),
pero está agotada; `alternativas` ofrece solo la **14**, una talla arriba, porque se pidió espacio para
crecer, y la 14 sí hay. La respuesta trae `corregida_por_reglas: true`, el `motivo` y la 12 en
`descartadas`. La 14 muestra 0 % de confianza porque la eligió la regla, no el modelo.

## 4. Tres modelos y por qué el árbol es el predeterminado

En clase vimos árbol de decisión, Random Forest y red neuronal. La API carga los tres y la app deja
elegir. Los comparé con los mismos datos y la misma partición 80/20 (`entrenamiento/comparar_modelos.py`;
el resultado completo está en `entrenamiento/datos/comparacion_modelos.txt`):

- **Exactitud**: aciertos sobre los 2,000 alumnos de prueba (el 20 % que no se usó para entrenar).
- **Validación cruzada**: promedio de 5 pliegues sobre el 80 % de entrenamiento; el ± es la desviación
  estándar, en puntos porcentuales.
- **Caso estrella**: la talla que prefiere cada modelo en el caso de la sección 3.

| Modelo | Exactitud | Validación cruzada | `.joblib` | Caso estrella |
|---|---|---|---|---|
| Árbol de decisión | 88.3 % | 86.7 % ± 0.8 | 23 KB | 12 (94 %) |
| Random Forest | 87.8 % | 86.6 % ± 1.3 | 5.2 MB | 12 (92 %) |
| Red neuronal (MLP) | 85.8 % | 85.0 % ± 0.7 | 108 KB | 12 (96 %) |

El árbol y el bosque empatan: sus diferencias (0.5 puntos en prueba y 0.1 en validación cruzada) son
menores que lo que varían los pliegues. El árbol pesa unas 230 veces menos (23 KB contra 5.2 MB),
entrena al instante y se puede leer como una serie de reglas (`export_text`, que imprime
`entrenar_modelos.py`); por eso es el predeterminado. La red queda abajo en los dos números. Los tres
prefieren la 12 en el caso estrella, así que la regla de la talla agotada corrige igual con cualquiera.

**Dónde se equivoca el árbol.** El recall por talla (de los alumnos que de verdad eran de esa talla,
cuántos acertó) va de 80 % en la M a 95 % en la 4. De sus 234 errores en los 2,000 alumnos de prueba,
220 (94 %) fueron con la talla de al lado. Los más frecuentes: a 22 de los 250 alumnos de talla 12 les
dijo 14, y a 18 de los 257 de talla 8 les dijo 6. Es decir, cuando falla suele dar una talla más grande
o más chica, no una muy lejana.

## 5. Limitaciones

- No hay uniformes por escuela ni tallas especiales: cada prenda pertenece a un solo nivel. Si las
  medidas piden una talla que el nivel no fabrica, el sistema manda a consultar en tienda; no sugiere la
  prenda de otro nivel.
- Los datos son sintéticos: el 88 % mide qué tan bien aprendió el árbol la regla con la que generé los
  datos (`generar_dataset.py`), no el acierto con alumnos reales.
- Registrar un pedido no descuenta existencias.
- Nada impide registrar dos veces el mismo pedido: con el botón atrás del navegador se vuelve al
  formulario y desde ahí se puede registrar otra vez. Evitarlo requeriría que el servidor reconociera
  una petición repetida.
- El folio son 8 caracteres hexadecimales al azar. Si saliera uno repetido (muy improbable), el
  guardado fallaría con un error 500.
