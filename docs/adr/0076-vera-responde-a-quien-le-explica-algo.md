# 76. Vera responde a quien le explica algo

Fecha: 2026-12-27 · Estado: aceptado; las respuestas que siguen a la primera, corregidas por el [77](0077-vera-mira-si-sobra-lo-que-va-a-decir.md); amplía el [70](0070-vera-cuida-la-guia-y-ninguna-pregunta-de-vce-queda-sin-respuesta.md)

## Contexto

Vera preguntó al grupo por el «actúa como un experto» y Juanjo le contestó con dos mensajes detallados. Ella puso un 👍 en cada uno y nada más: el
filtro tenía dicho que casi siempre basta con el emoticono. Juanjo: «una persona normal lo haría o es que no tiene nada que decirme?». Se le propuso
el cambio y lo aprobó («sí, hazlo»).

## Decisión

- **A quien contesta con una explicación (15 palabras o más), le responde con palabras**, de una a tres frases: qué le aclara, en qué cambia lo que creía
  o qué duda le queda. Sin resumirle lo que ha dicho, sin quedarse en dar las gracias y sin darle la razón por cortesía. A una contestación
  corta le sigue bastando el emoticono.
- **La piensa el modelo de las dudas**, con su cuaderno, la guía, lo que esperaba que le contestaran (ADR 0072) y lo demás dicho en la conversación. El filtro solo clasifica.
- **Espera a que la persona acabe**: tres minutos sin escribir, diez como mucho, y una sola respuesta para todos sus mensajes, también los que siguen sin
  usar «responder». El emoticono sale enseguida. Si mientras tanto pregunta algo, se contesta todo junto en ese momento.
- **Repregunta una vez por conversación**, como mucho, y puede callar si la conversación ya está cerrada.
- Lo pendiente se guarda en `estado-vera.json` (`esperan`), para que un reinicio no lo pierda, y se borra al contestar. Tres intentos.
- Lo que aprende se sigue recogiendo a la mañana siguiente; en esta respuesta no apunta nada, para no contarlo dos veces.

## Alternativas descartadas

- Que la frase la escriba el filtro: no ve el cuaderno ni la guía, y saldría un agradecimiento vacío.
- Contestar a cada mensaje al llegar: con dos seguidos serían dos respuestas, la primera a medio explicar.
- Que el filtro decida qué es una explicación: el número de palabras se comprueba sin IA y no cambia de un día a otro.

## Validación

- `pruebas/test_vera.py`, `test_a_quien_le_explica_algo_le_contesta_con_palabras_y_una_vez`.
- 27-12-2026, en el NAS con el modelo de verdad y sin publicar: con los dos mensajes de Juanjo, dos veces, una sola respuesta para los dos, que dice qué le aclara, discrepa
  con un estudio leído y repregunta. Unos 0,08 $ cada una. Un «a mí no» sigue recibiendo solo el emoticono.
- **Falta verlo en el grupo** con otras personas.

## Riesgos

- Más gasto por cada persona que se explica, dentro de los topes del ADR 0070. Si va justo, valen los límites por persona y por conversación.
- Que alargue una conversación acabada: por eso solo repregunta una vez y puede callar.
