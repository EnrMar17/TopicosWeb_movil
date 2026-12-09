# Capturas — Proyecto 1 (Uniformes escolares, 22121275)

Flujo pedido: **entradas → recomendación → reglas → registro → folio**.
Capturas de la app Flutter (versión web, tamaño de teléfono) hablando con Django. El pedido
`E4B19AD1` de las capturas está en `backend/db.sqlite3`. Se tomaron con la versión actual de la app.

La recomendación y el registro son dos pasos: **«Ver recomendación»** solo calcula la talla (`POST
recomendar/`, sin folio) y **«Registrar pedido»** guarda el pedido y da el folio (`POST pedidos/`).

| Archivo | Paso del flujo | Qué se ve |
|---|---|---|
| `01-catalogo.jpg` | Catálogo | Búsqueda «sueter» (sin acento) con el filtro de nivel Primaria: aparece el Suéter de primaria |
| `02-detalle-existencias.jpg` | Detalle | Suéter de primaria; la talla 12 aparece **agotada** |
| `03-formulario-entradas.jpg` | **Entradas** | Niña, 138 cm, 34 kg, 9.5 años, ajuste normal, con espacio para crecer; en «Modelo de IA» viene elegido el árbol; el botón dice «Ver recomendación» |
| `04-recomendacion-sin-registrar.jpg` | **Recomendación y reglas** | Talla 14 con «Modelo: Árbol de decisión»; el modelo prefería la 12 (94 %), agotada. Dice «Pedido sin registrar» y todavía no hay folio |
| `04b-ranking-y-boton-registrar.jpg` | Ranking | La 12 descartada, la 10 como alternativa y la 14 elegida, con el botón «Registrar pedido» |
| `04c-recomendacion-con-random-forest.jpg` | Otro modelo | El mismo caso con Random Forest: prefiere la 12 (92 %) y las reglas también dan la 14 |
| `05-pedido-registrado-con-folio.jpg` | **Registro y folio** | Después de «Registrar pedido» se abre el comprobante: folio `E4B19AD1`, resumen (prenda, talla 14 elegida por las reglas, precio, alumno, modelo y estado) y el botón «Cómo se decidió» |
| `06-consulta-por-folio.jpg` | Folio | Se escribe el folio en «Consultar folio» |
| `06b-pedido-recuperado.jpg` | Folio | El mismo pedido recuperado con `GET /uniformes/pedidos/<folio>/` en la pantalla «Detalle del pedido», con la recomendación completa (reglas y ranking) |
| `07-evidencia-api.txt` | Entradas y salidas en JSON | `modelos/`, `recomendar/` (sin folio, con el árbol y con `"modelo": "bosque"`) y `pedidos/` (con folio), con corrección, sin corrección, un caso rechazado (422) y un modelo que no existe (400) |
| `08-error-de-red.jpg` | Error de red | Con la conexión con el servidor cortada: mensaje y botón «Reintentar» |

Para repetirlas: levanta el servidor (`python manage.py runserver` en `backend/`) y corre la app
(`flutter run -d chrome --web-port 5000` en `app/`).
