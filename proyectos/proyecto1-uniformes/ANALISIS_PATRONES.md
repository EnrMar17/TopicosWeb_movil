# Proyecto 1 — Análisis de patrones (web y móvil)

**Enrique Martinez — 22121275** · Dominio #14, uniformes escolares: el recomendador decide la **talla**.

## 1. Servidor (Django, API JSON)

| Patrón | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Strategy** (equivalente) | `backend/uniformes/recomendador.py`: `RecomendadorIA` define `sugerir` y `RecomendadorArbol` la implementa | Que la vista dependa de scikit-learn; otro algoritmo sería otra subclase (hoy hay una sola) |
| **Adapter** | `recomendador.py` (`Sugerencia`) y `views._pedido_a_dict` | Que `predict_proba`, `classes_` o las columnas de la base lleguen al cliente |
| **Repository** | `backend/uniformes/repositorio.py` | Consultas del ORM repartidas en las vistas |
| **Front Controller** | `backend/plataforma/urls.py`, `backend/uniformes/urls.py` y el middleware `cors.py` | Que cada ruta resuelva por su cuenta el despacho y el CORS |
| **MVC** (MTV en Django) | `models.py` (modelo) y `views.py` (controlador); la vista es Flutter | Mezclar datos, negocio y presentación |

Las **reglas** (`backend/uniformes/reglas.py`) son aparte: el modelo propone y las reglas disponen.
Se puede agregar una regla sin reentrenar.

## 2. Cliente (Flutter) — `app/lib/`

| Patrón o idea | Dónde está | Qué inconveniente evita |
|---|---|---|
| **Capas** | `modelos/` (`fromJson`, `toJson`), `servicios/api_uniformes.dart` y `pantallas/` | Que cada pantalla arme URLs, lea JSON y maneje fallos de red; solo el servicio usa `http` |
| **Cliente delgado** | `pantallas/resultado_recomendacion.dart` solo muestra lo que resolvió el servidor; el pedido se registra hasta que el comprador lo confirma, y `POST pedidos/` vuelve a calcular en el servidor | Dos copias del modelo y las reglas que se desincronicen |
| **Navegación en pila** | `Navigator.push` y `popUntil` (`widgets/navegacion.dart`): catálogo → detalle → formulario → resultado | Una sola pantalla con todo; el resultado se reutiliza al consultar un folio |
| **Estado local** | `StatefulWidget` + `setState` (`_cargando`, `_error`) y widgets compartidos en `widgets/` | Complejidad sin necesidad, porque la fuente de verdad es el servidor |

Los rangos se validan en Flutter y en `views.py`: la app para responder rápido, y **el servidor es
la autoridad**.

## 3. Frente al ejemplo de clase

El ejemplo elegía el **medio de transporte** de un paquete según distancia, peso, clima y tráfico.
Mi sistema elige la **talla de uniforme** (4 a 16, CH, M o G) según estatura, peso, edad, género,
nivel, ajuste y espacio para crecer. El flujo es el mismo (dataset sintético, árbol, `.joblib`,
reglas, API y folio); cambian las reglas: en vez de «el dron no vuela de noche», dicen «esa talla
no se fabrica para primaria», «está agotada» o «esa edad no corresponde al nivel».

**Caso en que las reglas corrigen al modelo.** Suéter de primaria, niña de 138 cm, 34 kg, 9.5 años,
con espacio para crecer. El árbol prefiere la **12** (94 %), que está agotada; la regla de
sustitución elige la **14**, una talla arriba, y no baja porque se pidió crecer. La respuesta trae
`corregida_por_reglas: true`, el `motivo` y la 12 en `descartadas`. La 14 muestra 0 % de confianza
porque la eligió la regla, no el modelo.

## 4. Limitaciones

- No hay uniformes por escuela ni tallas especiales: cada prenda es de un solo nivel. Si las medidas
  piden una talla que el nivel no fabrica, el sistema manda a consultar en tienda y no sugiere otro nivel.
- Los datos son sintéticos: el 88 % de exactitud mide cuánto aprendió el árbol mi regla de
  generación, no el acierto con alumnos reales.
- La tabla de tallas por nivel está duplicada en `reglas.py` y `generar_dataset.py`.
- No apliqué Facade, Observer ni Factory: `views.recomendar` es corto, guardar un pedido no dispara
  nada más y hay un solo recomendador.
- El pedido no descuenta existencias, y una colisión de folio (improbable) daría un error 500.
