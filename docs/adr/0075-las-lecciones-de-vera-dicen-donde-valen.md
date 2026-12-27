# 75. Las lecciones de Vera dicen dónde valen

Fecha: 2026-12-27 · Estado: aceptado

## Contexto

Lo que Juanjo corrige a Vera por privado se guarda en su libreta (ADR 70), que solo leía al escribir en el grupo. Si le decía algo general sobre la guía
(«más ejemplos», «más corta»), o quedaba como una sugerencia que se decide una sola vez, o como una lección que la revisión del sábado no veía.
Juanjo preguntó si convenía que las leyera también al trabajar en la guía y aprobó la propuesta («sí, hazlo así»).

## Decisión

- **Cada lección lleva `donde`**: `grupo`, `guia` o `ambos`. Lo decide Vera por lo que le dice y lo confirma al apuntarla («Apuntado para la guía»).
  Se cambia diciéndoselo («la 2 es para la guía»). Las que no lo llevan son del grupo.
- **Al escribir en el grupo lee las del grupo**; las de la guía se copian en `sugerencias/lecciones-guia.json` cada vez que cambia la libreta.
- **En `guia-vibe` las leen quien decide, quien escribe y quien examina** (`lecciones.de_juanjo`), detrás del criterio y por encima de él. Si solo las
  leyera Vera, el examinador podría rechazar lo que se pidió.
- **Tienen límites**: un dato sigue necesitando su fuente, las ideas de fondo no cambian y no obligan a rehacer lo que ese día no se toca.
- **Lo permanente y lo puntual**: lo que vale para cualquier página es una lección; un cambio concreto sigue siendo una sugerencia para el sábado.
- El tope de 500 palabras es de la libreta entera. Al resumirla solo se juntan las que valen en el mismo sitio; lo comprueba un programa.

## Alternativas descartadas

- Que todas valgan en los dos sitios: «sé breve al preguntar» acortaría la guía, y «más ejemplos» alargaría sus mensajes.
- Pasarlas a las lecciones de `guia-vibe` (su ADR 6): esas salen de fallos, se ponen a prueba y se retiran a los dos meses. Las de Juanjo no caducan.

## Validación

- `pruebas/test_vera.py`, `test_cada_leccion_vale_donde_dice`; en `guia-vibe`, `pruebas/test_puertas.py`.
- 27-12-2026, en el NAS con el modelo de verdad y en una copia: cinco correcciones (una para la guía, un cambio puntual, una para el grupo, una para los
  dos y un cambio de sitio), todas como tocaba. 0,03 $ entre todas.
- **Falta verlo en la revisión del sábado.**

## Seguridad

- El archivo solo lo escribe vera-bot, al recibir una corrección de la cuenta de Juanjo. `guia-vibe` lo ve en solo lectura.
