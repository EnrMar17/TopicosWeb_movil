# Capturas — Proyecto 2 (Asistente del comprador, 22121275)

App Flutter (versión web, tamaño de teléfono) hablando con Django. El pedido `9FFC91D1` está en
`backend/db.sqlite3`: suéter de primaria, niña de 138 cm, 34 kg, 9.5 años, con espacio para crecer.
Se tomaron el 1 de diciembre de 2026, salvo la 03, la 06 y la 08, que se volvieron a tomar el 8 de diciembre:
la 03 con el texto nuevo de la sugerencia «Mi pedido», la 06 cuando el asistente empezó a decir qué anotó
y la 08 con una edad en años enteros. El selector de modelo está en el formulario; el chat usa el árbol.
En cada una se borró antes la conversación para que se vea un solo caso.

| Archivo | Caso | Qué se ve |
|---|---|---|
| `01-chat-inicio.jpg` | — | Pantalla del chat con sugerencias |
| `02-chat-saludo.jpg` | **Saludo** | «hola, buenas tardes» → el asistente dice qué puede hacer |
| `03-chat-consulta-con-folio.jpg` | **Consulta con folio** | «consultar mi pedido 9FFC91D1» → datos reales del pedido y su tarjeta |
| `04-chat-explicar-talla.jpg` | **Explicar la talla** | «por que me salio esa talla en el pedido 9FFC91D1» → el modelo prefería la 12 y las reglas eligieron la 14 (lo lee de lo guardado, no lo recalcula) |
| `05-chat-pregunta-dominio-y-fuera-de-dominio.jpg` | **Dominio** y **fuera de dominio** | «puedo cambiar la talla» (cita la política de cambios con su fecha) y «cual es el clima en marte», que no contesta |
| `06-chat-pedir-talla-datos-faltantes.jpg` | **Pedir talla** | «que talla le compro a mi hijo»: anota «niño», explica cómo medir, da las tallas por nivel y qué falta. Luego «mide 160 cm y pesa 80 kilos»: anota las medidas, no repite la guía y solo pide prenda, nivel y edad |
| `07-chat-talla-sugerida.jpg` | Pedir talla | Pantalón de secundaria, niño de 13 años, 155 cm, 45 kg: el recomendador sugiere la 14 con 95 % de confianza y la tarjeta muestra las existencias |
| `08-chat-talla-corregida-por-reglas.jpg` | Reglas | Suéter de primaria, niña de 9 años, 138 cm, 34 kg, «con espacio para crecer» → el modelo prefería la 12 (94 %), está agotada y se sugiere la 14 |

Para repetirlas: levanta el servidor (`python manage.py runserver` en `backend/`), corre la app (`flutter run -d chrome --web-port 5000` en `app/`) y entra al chat con el botón «Asistente».
