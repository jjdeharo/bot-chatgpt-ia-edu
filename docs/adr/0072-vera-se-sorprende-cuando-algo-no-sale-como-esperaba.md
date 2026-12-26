# 72. Vera se sorprende cuando algo no sale como esperaba

Fecha: 2026-12-26 · Estado: aceptado

## Contexto

Juanjo preguntó si en Vera, además de la curiosidad, estaba la sorpresa, en el sentido de «Sorpresa y curiosidad»: lo improbable que es lo que se
observa según el propio modelo. Estaba a medias. Su curiosidad (ADR 0071) nacía de no saber, no de equivocarse: preguntaba al grupo sin anotar qué
esperaba, y si lo que le contaban contradecía una ficha comprobada, las dos se quedaban guardadas sin que pasara nada. Aprobó añadirla.

## Decisión

- **Lo que espera, antes de saberlo.** Justo antes de publicar una pregunta suya, Sonnet anota una frase que las respuestas puedan desmentir
  (`esperar`). No se publica, para no condicionar a la gente. Si no tiene motivos para esperar nada, queda vacía.
- **La comparación.** Al recoger las respuestas, otra llamada (`comparar`) las pone frente a lo que esperaba y a las fichas más cercanas del cuaderno.
  Va aparte del resumen para que lo que esperaba no influya en cómo se resume lo que contaron. Dice «sí», «en parte», «no» o «no se sabe».
- **En una conversación**, si lo que le cuentan contradice una ficha que ha abierto, lo apunta con `apuntar_sorpresa`. Una conversación
  cuenta como una persona, por mucho que se insista.
- **El efecto** (`Cuaderno.sorpresa`). La ficha queda en duda, y así lo ve Vera en el índice y al abrirla. La pregunta de por qué pasa delante de las demás.
  Al investigarla, el encargo le pide una explicación que dé cuenta de las dos cosas, sin defender lo que creía ni cambiar de idea sin más.
- **Pesa según la fuente.** Con una persona, la ficha sigue como comprobada, en duda; con dos, pasa a suposición. Si tras dos intentos no se aclara,
  también.
- **Sin cifras.** No se calcula ninguna sorpresa ni se le piden probabilidades, que se inventaría.
- Juanjo lo ve con `/cuaderno`: lo último que no esperaba y cuántas veces ha acertado.

## Alternativas descartadas

- Pedir la previsión y el resumen en la misma llamada: vería las respuestas antes de decir qué esperaba.
- Que una sola persona tumbe una ficha comprobada: un caso puede tener otra causa.
- Preguntarle qué esperaba después de leer las respuestas: siempre parecería que lo sabía.

## Validación

- `pruebas/test_vera.py`: la previsión se anota antes de publicar y no sale en el grupo; una persona no tumba la ficha y dos sí; insistir no suma;
  se investiga lo primero; la ficha nueva sustituye a la dudosa; si la comparación falla, lo contado se guarda igual.
- 26-12-2026, en el NAS con los modelos de verdad y sin publicar nada. Cinco comparaciones inventadas: dos sorpresas, dos que encajaban (una con un caso
  suelto en contra) y una sin previsión, todas como tocaba. La primera redacción daba previsiones que se cubrían («pero varios contarán que
  también…») y otras sin motivo; se corrigió y ya no.
- Ante alguien que contaba que la voz sí suena en Android sin tocar nada, contestó «pues yo creía que en Android también hacía falta tocar algo» y lo
  apuntó. Investigó un choque con la ficha del chat largo (0,25 $): la rehízo y dejó una pregunta nueva para el grupo.
- La previsión y la comparación cuestan menos de 0,02 $ por pregunta. Lo que investiga sigue dentro de los 6 $ al mes.
- **Falta verlo en el grupo.** Si tras diez preguntas contestadas acierta siempre, sus previsiones son demasiado vagas y hay que revisarlas.

## Riesgos

- Alguien puede llevarle la contraria a propósito para que investigue lo que no toca. Se limita a una duda por conversación y ficha, y al presupuesto.
- Dos conversaciones de la misma persona cuentan como dos: no se guarda quién habla. Lo peor es que una ficha buena se vuelva a comprobar.
- Si las respuestas de los días siguientes le dan la razón, la ficha sigue en duda hasta que la investigue.
