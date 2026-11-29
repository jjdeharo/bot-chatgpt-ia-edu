# 55. El texto del aviso del diario, como mensaje enriquecido

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

El texto del aviso de cada mañana (ADR 0054) salía como mensaje normal de Telegram, en HTML. Los mensajes normales
no tienen listas: los puntos eran líneas con «•» delante. Juanjo lo vio el 29-11-2026: «Pone listas pero no son
realmente listas sino texto plano». Desde el Bot API 10.1 (11-06-2026), Telegram tiene mensajes enriquecidos
(`sendRichMessage`) con listas, encabezados y tablas, que el bot ya usaba en las respuestas por privado (ADR 0015).
Ese ADR dejó fuera los avisos sin dar un motivo.

## Decisión

- **El texto del aviso sale como mensaje enriquecido** en el HTML de estos mensajes (`rich_message.html`): la primera
  línea (el número del diario) resaltada y en negrita, la fecha, el saludo, los puntos en una lista de verdad
  (`<ul>`) y el enlace. Todo va dentro de bloques (`<p>`, `<ul>`), porque fuera de ellos Telegram interpreta también
  Markdown, y en HTML el `$` no es una fórmula.
- **La primera línea, resaltada (`<mark>`)**: Juanjo pidió color, pero estos mensajes no lo admiten. Se le mandaron
  dos pruebas, encabezado y resaltado, y eligió el resaltado. El color del resaltado lo pone la aplicación de cada
  persona.
- **Una línea en blanco entre la fecha y el saludo** (Juanjo, 29-11-2026): entre párrafos, Telegram no deja hueco, y
  un `<p>` vacío lo descarta. Se le mandaron pruebas y dos `<br>` al final de la fecha dejan la línea; un párrafo con
  un espacio de no separación, igual, pero es más rebuscado. `rico.py` quita esos saltos al sacar el texto.
- **Si Telegram lo rechaza, sale como antes**, en HTML normal y con los «•» (`diario_grupos.enviar`). La portada,
  el primer mensaje, sigue igual.
- **Lo que lee los grupos con la cuenta de Juanjo saca su texto** (`rico.py`, 1.27.1): un mensaje enriquecido trae
  el texto en `rich_message` y deja `message` vacío. Lo mismo en `memoria-telegram`, en `boletin-semanal` y en la
  skill `telegram`. Los puntos salen como «• …», así que el diario y los cuadernos ven lo mismo que antes.

## Alternativas descartadas

- Markdown enriquecido: en él, `$…$` es una fórmula y habría que escapar el texto del diario.
- Encabezado (`<h3>`) para la primera línea: Juanjo prefirió el resaltado.

## Evidencia

- Documentación del Bot API, «Rich HTML style» y `sendRichMessage` (consultada el 29-11-2026, versión 10.5 del
  22-11-2026): sirve para supergrupos y admite `disable_notification`; las etiquetas no incluyen color.
- Prueba del 29-11-2026: el aviso de ese día, mandado por privado a Juanjo, lo aceptó Telegram; Telethon 1.45 lo
  recibe con `message` vacío y el contenido en `rich_message`, y `rico.py` da el mismo texto que el aviso en HTML.
  `editMessageText` con `rich_message` convierte un mensaje normal ya enviado en enriquecido: así se editaron los
  avisos de ese día.

## Riesgos y limitaciones

- No se sabe qué ve quien tiene una versión de Telegram anterior a junio de 2026: la documentación no lo dice.
