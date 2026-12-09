# Proyecto 2 — Análisis de patrones (web y móvil), actualizado

**Enrique Martinez — 22121275** · Dominio #14, uniformes escolares. Parte del Proyecto 1 (el recomendador
de **talla**) y le agrega un asistente entrenado que conversa con el comprador.

## 1. Servidor: recomendador y pedidos (del Proyecto 1)

| Patrón | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Strategy** | `backend/uniformes/recomendador.py`. `RecomendadorIA` es la interfaz, con un solo método: `sugerir(alumno, agotadas)`. `RecomendadorModelo` la implementa y recibe la clave del modelo (`arbol`, `bosque` o `red`), con la que carga su `.joblib`. En términos del patrón, el contexto es `RecomendadorModelo` y las estrategias son los tres modelos de scikit-learn (árbol, bosque y red): los tres responden a `predict_proba`, así que el mismo código sirve con cualquiera, y en cada petición se usa el que pidió la app. Las pruebas ponen un modelo falso en su lugar | Que la vista o el asistente importen scikit-learn o tengan un `if` por algoritmo: solo llaman a `obtener_recomendador(clave).sugerir(...)` |
| **Adapter** | `RecomendadorModelo.sugerir` convierte lo que devuelve scikit-learn (un arreglo de probabilidades en el orden de `classes_`) en una `Sugerencia` con talla, confianza, ranking y motivo. Después, `views._recomendacion_a_dict` y `views._pedido_a_dict` convierten la `Sugerencia` o el `Pedido` guardado en el JSON de la API | Que el cliente reciba arreglos de NumPy o las columnas de la base, y que un cambio en la base cambie la API |
| **Repository** | `backend/uniformes/repositorio.py`: `RepositorioCatalogo` (listar, obtener, existencias y tallas agotadas) y `RepositorioPedidos` (crear y buscar por folio). Las vistas nunca usan `Prenda.objects` ni `Pedido.objects` | Consultas del ORM repartidas en las vistas; además, la búsqueda sin acentos vive en un solo lugar |
| **Front Controller** | Toda petición entra por el despachador de URLs de Django: `plataforma/urls.py` manda lo que empieza con `uniformes/` a `uniformes/urls.py`, que elige la vista. El middleware `uniformes/cors.py` revisa todas las peticiones y respuestas | Que cada vista resuelva por su cuenta la ruta y los encabezados CORS |
| **Facade** (ligera) | `views._calcular` hace los pasos en orden: leer el JSON, buscar la prenda, validar los rangos, elegir el modelo y pedir la sugerencia (modelo + reglas). La usan `recomendar` y `crear_pedido`; esta última además guarda el pedido | Que la app haga varias llamadas o conozca esos pasos: manda un solo `POST` |
| **MVC** (MTV en Django) | Modelo: `models.py` (`Prenda`, `Existencia`, `Pedido`). Controlador: `views.py`. Vista: la app Flutter, porque Django no genera páginas HTML, solo JSON | Mezclar datos, negocio y presentación |
| **Carga única** | `obtener_recomendador` guarda cada modelo en caché (`lru_cache`), así que cada `.joblib` se lee una sola vez mientras corre el servidor. `plataforma/wsgi.py` carga el árbol al arrancar | Leer el archivo del modelo en cada petición |

**Reglas del negocio** (`backend/uniformes/reglas.py`). Están separadas del modelo: el modelo propone y las
reglas deciden. **Antes del modelo**, `razon_rechazo` rechaza una edad que no corresponde al nivel o
medidas que no son creíbles (422). **Después**, `razon_descarte` revisa que la talla se fabrique para el
nivel y que haya existencias; si no, `alternativas` propone la de arriba, y la de abajo solo si no se
pidió ajuste holgado ni espacio para crecer. Si ninguna sirve, responde 409. Se pueden cambiar sin
reentrenar.

## 2. Servidor: asistente (nuevo)

| Patrón | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Adapter** | `ClasificadorIntenciones` (`asistente.py`) envuelve el modelo de scikit-learn: prepara el texto (cambia el folio por la palabra «folio»), pide las probabilidades y entrega una `Comprension` con la intención, la confianza y si quedó por debajo del umbral de 0.30 (en ese caso la intención es `no_se`) | Que el resto del asistente trabaje con arreglos de probabilidades, nombres de clases o el umbral |
| **Inyección de dependencias** | `Asistente` recibe el clasificador y el recuperador al crearse, y en cada mensaje recibe la «tienda»: `views.TiendaParaAsistente`, con cuatro métodos (`pedido`, `productos`, `existencias` y `recomendar`) que usan el repositorio y el recomendador. `asistente.py` no importa Django | Acoplar el asistente a la base de datos y a los `.joblib`: las pruebas lo arman con `ClasificadorFalso`, `RecuperadorFalso` y `TiendaFalsa` |
| **Carga única** | `obtener_asistente()` con `lru_cache`: el clasificador y los índices TF-IDF de los corpus se construyen una sola vez, y `wsgi.py` los carga al arrancar. Si falta `modelo_asistente.joblib`, la ruta responde 503 | Cargar el modelo y rearmar los índices en cada mensaje |

**Recuperación por tema** (una decisión de diseño, no un patrón del catálogo). La intención decide en qué
corpus se busca: `pedir_talla` en `corpus/tallas.json` y `pregunta_cambios` en `corpus/cambios.json`
(`CORPUS_POR_INTENCION`). Dentro de ese corpus, `RecuperadorCorpus` elige el texto más parecido a la
pregunta (TF-IDF y similitud coseno). La respuesta cita el texto tal cual, con su documento y su fecha;
no redacta nada nuevo. Así una pregunta de cambios nunca recibe un texto de medidas, y si ningún texto se
parece, el asistente dice que no tiene esa información.

## 3. Cliente (Flutter) — `app/lib/`

| Patrón o idea | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Capas** | `modelos/` (clases con `fromJson`; `Alumno` también tiene `toJson`), `servicios/api_uniformes.dart` (el único archivo que usa `http`, también para el chat con `preguntarAsistente`; convierte los fallos de red en `ErrorApi`) y `pantallas/` | Que cada pantalla arme URLs, lea JSON y maneje los errores de red a su manera |
| **Cliente delgado** | La app no calcula tallas ni interpreta mensajes: muestra lo que responde el servidor. «Ver recomendación» llama a `recomendar/`, que no guarda nada, y «Registrar pedido» llama a `pedidos/`, que vuelve a calcular en el servidor. En el chat, el servidor decide la respuesta y manda aparte los datos de las tarjetas | Tener el modelo, las reglas o el asistente en dos lugares y que se desincronicen |
| **Navegación en pila** | `Navigator.push` para avanzar: catálogo → detalle → formulario → resultado. Al registrar, `pushReplacement` cambia el resultado por el comprobante (`pantallas/pedido_registrado.dart`), así que la flecha de regresar no vuelve al resultado ya registrado. `irAlInicio` (`widgets/navegacion.dart`) vuelve al catálogo con `popUntil`. El chat se abre con el botón «Asistente» del catálogo | Una sola pantalla con todo. El chat reutiliza las pantallas de detalle y de resultado en lugar de tener las suyas |
| **Estado local** | `StatefulWidget` + `setState` en cada pantalla. La conversación (`_mensajes`, `_contexto` y la respuesta pendiente) son variables del archivo `chat_asistente.dart`, no del widget, así que sigue ahí al salir del chat y volver mientras la app esté abierta; «Borrar conversación» la vacía | Una biblioteca de estado (BLoC, Riverpod) que la app aún no necesita |
| **Composición** | `widgets/`: `burbujas.dart` (`Burbuja`, `Escribiendo`, `AvatarAsistente`), `tarjetas_chat.dart` (`TarjetaTalla`, `TarjetaPedido`, `TarjetaProducto`), `estados.dart`, `ranking.dart`, `comunes.dart` y `navegacion.dart` | Repetir en cada pantalla las burbujas, las tarjetas, la carga, el error de red y el ranking |
| **Tema único** | Los colores de la marca (`azulUniforme` y `ambarUniforme`) están en `widgets/comunes.dart`, y `tema.dart` arma con ellos el tema de Material | Colores y estilos repetidos en cada pantalla: cambiar la paleta es cambiar esos dos archivos |

## 4. Qué cambia en el cliente y qué en el servidor

El modelo, las reglas y los corpus viven **solo en el servidor**; ningún `.joblib` está en Flutter. Los
rangos de estatura, peso y edad del formulario se validan también en la app para avisar antes de enviar,
pero manda `views.py`.

| | Cliente (Flutter) | Servidor (Django) |
|---|---|---|
| **Nuevo** | `pantallas/chat_asistente.dart`, `widgets/burbujas.dart`, `widgets/tarjetas_chat.dart`, `modelos/respuesta_asistente.dart`, `preguntarAsistente` y el botón «Asistente» del catálogo | `asistente.py`, `texto.py`, `datos_talla.py`, `corpus/`, `modelo_asistente.joblib`, la ruta `asistente/` y `TiendaParaAsistente` en `views.py` |
| **Maneja** | Enviar mensajes, mostrar que el asistente está escribiendo, errores de red, tarjetas y guardar el `contexto` | Validar el mensaje (400 si no es texto o pasa de 500 caracteres), modelo ausente (503), la intención, los datos del alumno y la respuesta |
| **Envía** | `mensaje` y `contexto` | `intencion`, `confianza`, `respuesta` y, según el caso, `folio`, `pedido`, `productos`, `ficha`, `fuentes`, `contexto` y `accion` |

## 5. Recomendador frente a asistente

| | Recomendador | Asistente |
|---|---|---|
| **Contesta** | ¿Qué talla le queda? | ¿Qué quiere saber el comprador? |
| **Modelo** | Árbol de decisión (o bosque o red, en el formulario) + reglas | Regresión logística sobre TF-IDF |
| **Decide** | La talla | La intención y qué respuesta armar |

**El asistente no decide tallas.** Cuando ya tiene prenda, nivel, niño o niña, estatura, peso y edad,
llama a `tienda.recomendar`, que pasa por la misma validación (`_leer_alumno`) y el mismo recomendador
que el formulario, siempre con el árbol y sin registrar pedido. Si faltan datos, dice cuáles. Ante «¿por
qué me salió esa talla en el pedido 9FFC91D1?» lee el `motivo` guardado en ese pedido; no lo recalcula.
Los datos que ya dio el comprador viajan en `contexto` de un mensaje al siguiente, y el servidor no
confía en él: `limpiar_contexto` descarta claves desconocidas y valores que no corresponden.

## 6. Frente al ejemplo de clase

El ejemplo elegía el **medio de transporte** de un paquete (moto, bicicleta, camioneta o dron) según
datos como distancia, peso, clima, tráfico y hora. Mi sistema elige la **talla de uniforme** (4, 6, 8,
10, 12, 14, 16, CH, M o G) según estatura, peso, edad, género, nivel, ajuste y espacio para crecer. El
flujo es el mismo; cambian las reglas: en vez de «el dron no vuela de noche», dicen «esa talla no se
fabrica para primaria», «está agotada» o «esa edad no corresponde al nivel».

**Caso en que las reglas corrigen al modelo** (el mismo del README y de las capturas). Suéter de
primaria, niña de 138 cm, 34 kg, 9.5 años, con espacio para crecer. El árbol prefiere la **12** (94 %),
pero está agotada; `alternativas` ofrece solo la **14**, una talla arriba, porque se pidió espacio para
crecer, y la 14 sí hay. La respuesta trae `corregida_por_reglas: true`, el `motivo` y la 12 en
`descartadas`. La 14 muestra 0 % de confianza porque la eligió la regla, no el modelo.

## 7. Tres modelos y por qué el árbol es el predeterminado

En clase vimos árbol de decisión, Random Forest y red neuronal. La API carga los tres y el formulario
deja elegir; el chat usa siempre el árbol. Los comparé con los mismos datos y la misma partición 80/20
(`entrenamiento/comparar_modelos.py`; el resultado completo está en
`entrenamiento/datos/comparacion_modelos.txt`):

- **Exactitud**: aciertos sobre los 2,000 alumnos de prueba (el 20 % que no se usó para entrenar).
- **Validación cruzada**: promedio de 5 pliegues sobre el 80 % de entrenamiento; el ± es la desviación
  estándar, en puntos porcentuales.
- **Caso estrella**: la talla que prefiere cada modelo en el caso de la sección 6.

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

## 8. Limitaciones

- No hay uniformes por escuela ni tallas especiales: cada prenda pertenece a un solo nivel. Si las
  medidas piden una talla que el nivel no fabrica, el sistema manda a consultar en tienda; no sugiere la
  prenda de otro nivel.
- Los datos de tallas son sintéticos: el 88 % mide qué tan bien aprendió el árbol la regla con la que
  generé los datos (`generar_dataset.py`), no el acierto con alumnos reales.
- Registrar un pedido no descuenta existencias, y el folio son 8 caracteres hexadecimales al azar: si
  saliera uno repetido (muy improbable), el guardado fallaría con un error 500.
- Nada impide registrar dos veces el mismo pedido: con el botón atrás del navegador se vuelve al
  formulario y desde ahí se puede registrar otra vez. Evitarlo requeriría que el servidor reconociera
  una petición repetida.
- El asistente se entrenó con 437 frases que escribí yo, en 8 intenciones; su validación cruzada es de
  **80.6 %**. El 94 % de `preguntas_prueba.csv` está inflado, porque amplié el entrenamiento después de
  ver qué frases fallaban.
- Solo cita 6 textos ficticios y no redacta información nueva. `datos_talla.py` entiende cifras
  («1.38 m», «138 cm»), pero no «metro y medio».
