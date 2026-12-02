# 59. «Avísame si lo aprendes»: contestar después lo que no se supo, con permiso

Fecha: 2026-12-01 · Estado: aceptado; encendido en Karla el mismo día y en el Bot de IA Educativa el 02-12-2026

## Contexto

Lo que un bot no sabe responder se guarda para mejorarlo, sin la cuenta ni el nombre de quien pregunta (ADR 0007):
el 01-12-2026 había 37 preguntas así de Karla y 16 del Bot de IA Educativa. Al pensar cómo hacer que los agentes del
NAS se ayuden entre sí (Vilamussol, ADR 0005 de ese repositorio), salió que Karla podría repasar esas preguntas cuando
entra documentación nueva y contestar a quien las hizo. Pero no se sabe quién las hizo, a propósito. Se le plantearon
a Juanjo dos caminos: que Karla solo tache de su lista lo que ya sabría responder, o que ofrezca un botón para que la
persona decida si quiere que se le avise. Eligió el botón («opción b»). Recordó además que los bots pagan API, que es
dinero aparte de su suscripción.

Ya había un precedente: «Preguntar en el grupo» (ADR 0023) guarda la cuenta de la persona, con su permiso, para
hacerle llegar las respuestas del grupo.

## Decisión

1. Bajo una respuesta que el bot da por no resuelta (las mismas en que se ofrece «Preguntar en el grupo»), un botón
   más: **«Avísame si lo aprendes»**. También sale al pulsar 👎.
2. **Solo al pulsarlo** se guarda la pregunta con el chat y el idioma (`datos/avisame-karla.json`), 60 días como
   mucho, y se le dice así al confirmarlo, con un botón **«No me avises»** que lo borra en el momento. Las preguntas
   sin resolver siguen guardándose aparte y sin nada de quién pregunta, como siempre.
3. Con la limpieza de cada hora, el bot vuelve a intentar algunas de las apuntadas: **tres al día como mucho**, cada
   una como mucho cada tres días, sin historial y con el **modelo barato** (Haiku). Cada intento se apunta en el gasto
   del mes. Con esos topes el gasto queda por debajo de 1 USD al mes (estimado con lo que cuesta hoy una pregunta a
   Haiku; se verá en el gasto real).
4. Si esta vez hay respuesta, se le manda a la persona, encabezada por su pregunta, con 👍/👎, y la pregunta y el chat
   se borran. Si no, se queda apuntada hasta que caduque; al caducar se borra sin escribirle.
5. Se enciende con `AVISAME=1` en el contenedor. Solo lo ofrece un bot que sepa volver a preguntar
   (`volver_a_preguntar`): Karla y, desde el 02-12-2026, el Bot de IA Educativa.

## Encendido

Juanjo aprobó los siete textos en castellano el 01-12-2026 («ok con lo de karla»). Después se tradujeron al catalán,
gallego, euskera e inglés y se encendió en Karla con `AVISAME: "1"` en `nas/compose.yml`. En el Bot de IA Educativa
se encendió el 02-12-2026, con la revisión semanal del mochuelo (ADR 0061): vuelve a preguntar en todos los grupos
y en la lengua de la persona.

## Validación

`pruebas/test_avisame.py`: sin encender no hay botón ni reintentos; solo se guarda al pulsar; no se duplica; «No me
avises» borra la pregunta y el chat; el tope diario y el de tres días se cumplen; cada intento se apunta en el gasto;
al contestar se borra; lo caducado no sale. Las 298 pruebas del repositorio pasan.

Probado con Telegram de verdad el 01-12-2026, con la cuenta de Juanjo. La primera vez el botón salía y al pulsarlo
no pasaba nada: Karla reparte sus botones con una función propia (`boton_karla`) y el botón nuevo solo estaba en la
del bot general. Corregido, con una prueba que mira las dos.

## Riesgos

- Volver a preguntar con Haiku puede dar por buena una respuesta peor que la de Sonnet. Por eso lleva 👍/👎: con 👎
  vuelve a las sin resolver.
- Una pregunta apuntada con imágenes se reintenta solo con su texto.
