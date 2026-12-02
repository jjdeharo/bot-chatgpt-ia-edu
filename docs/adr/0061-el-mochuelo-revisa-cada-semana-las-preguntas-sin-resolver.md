# 61. El Mochuelo revisa cada semana las preguntas sin resolver

Fecha: 2026-12-02 · Estado: aceptado; la primera revisión, el martes 8-12-2026

## Contexto

Lo que Karla y el Bot de IA Educativa no saben contestar se guarda sin quién lo preguntó (ADR 0007). Hasta ahora
lo revisaba Juanjo con el agente del portátil: el agente investigaba, proponía y él aprobaba. El 02-12-2026, tras
una revisión de cada bot (dos recetas nuevas para Karla y el ADR 0060), lo dijo: «en este tema siempre hacemos lo
mismo, te pido que hagamos las preguntas y te digo que sí a todo porque yo no tengo los conocimientos. ¿Esto lo
podría hacer el Mochuelo? Habría que darle todas las herramientas que necesite». Pidió además que quien quisiera
recibiera después la respuesta.

Se le propuso que el Mochuelo (el agente de Claude Code del NAS) lo hiciera una vez por semana, juntando las de
varios días; que una receta la validara otro agente antes de publicarse; que lo que sale fuera o cambia un bot
siguiera pasando por él; y encender «Avísame si lo aprendes» también en el Bot de IA Educativa. Preguntó si gastaría
más que hacerlo con el agente del portátil (no: los dos gastan de la suscripción, y la búsqueda va con un modelo
más barato) y si había que instalar eXeLearning (no: basta el código de la versión publicada). Lo aprobó: «de
acuerdo, hazlo así».

## Decisión

1. **Cuándo.** Los martes desde las 11:00, cuando el cartero de Vilamussol se lo pide al Mochuelo, si hay al menos
   tres preguntas nuevas o alguna lleva más de catorce días (ADR 0018 de Vilamussol). Sin agua normal (el límite
   semanal de la suscripción), se deja para la semana siguiente.
2. **Qué hace**, según sus normas (`nas/NORMAS-revision.md`): pone cada pregunta en una casilla (ya estaba bien; la
   respuesta estaba y no la encontró; se puede resolver con algo comprobable; no se puede saber). Para Karla, lo que
   se puede resolver lo investiga con subagentes de Sonnet 5.5, lo reproduce y escribe la receta en
   `fuentes/exelearning-recetas-probadas.md` de memoria-telegram. Del Bot de IA Educativa no se escriben recetas: lo
   que sabe sale de los grupos.
3. **Nadie valida su propio trabajo**: cada receta la comprueba, antes de publicarse, un subagente nuevo de Opus 5.5
   que solo recibe la pregunta, la receta y cómo se prueba, sin el razonamiento. Después el Mochuelo le hace la
   pregunta a Karla para ver que la usa.
4. **Sin preguntar**: las recetas validadas y lo que se genera de ellas. **Con el sí de Juanjo**: cambiar el código,
   las instrucciones o las reglas de un bot, y todo lo que sale fuera (incidencias en GitHub, mensajes en un grupo).
   Se lo propone numerado en un solo mensaje por el bot del Mochuelo, como el concejo, y él contesta cuando quiere.
   No con botones: las pulsaciones de botones de esos bots solo se pueden leer durante unos dos minutos.
5. **Gasto.** El Mochuelo y sus subagentes gastan de la suscripción. Preguntar a los bots gasta API de verdad: como
   mucho 1 USD por revisión.
6. **Las herramientas, en el NAS** (`/volume1/docker/pruebas-exelearning`, preparadas con
   `nas/pruebas-exelearning.sh`): la última versión publicada de eXeLearning con su orden de exportar, una orden que
   exporta con cualquier estilo (`nas/exe-exportar.py`, porque la opción `--theme` de eXeLearning no funciona), y
   Chromium y Firefox con Playwright, con un Node 22 aparte (el del NAS es el 18 y no se toca). Ocupa 3,1 GB.
   `nas/revision.py` dice cuántas preguntas hay sin revisar, las enseña, pregunta a un bot y marca la revisión como
   hecha (`datos/revision.json`). Lo que aprende cada revisión va a `docs/revision-aprendido.md`.
7. **A quien preguntó le llega la respuesta** si pulsó «Avísame si lo aprendes» (ADR 0059): el bot vuelve a probar
   su pregunta cada pocos días y, cuando la sabe, se la manda. Desde hoy también en el Bot de IA Educativa
   (`AVISAME=1`), que vuelve a preguntar en todos los grupos y en la lengua de la persona: entre tanto pueden haber
   hablado de ello. Con los mismos topes: tres reintentos al día.
8. **Lo revisa el agente del portátil la primera semana**; si sale bien, después va solo. A Juanjo le llega el resumen
   y el informe queda en `/volume1/docker/bot-chatgpt-ia-edu/revisiones/`.

## Validación

- En el NAS, la orden de exportar sacó el proyecto de ejemplo con el estilo Neo, y en Chromium y Firefox el menú
  salía envuelto y fijo, como debe, sin errores.
- `nas/revision.py` probado en el NAS: cuenta, enseña y marca como hechas las 53 preguntas de antes (revisadas a mano
  el 02-12-2026), y pregunta a los dos bots.
- `pruebas/test_avisame.py` cubre el reintento con la lengua. Las pruebas del repositorio pasan.
- La revisión entera del Mochuelo no se ha visto todavía: la primera será el 8-12-2026, si para entonces hay
  bastantes preguntas.

## Riesgos

- **Una receta mala la repite Karla.** Por eso la valida otro agente que no ha visto el razonamiento, y la receta dice
  qué se probó y qué no.
- **Las preguntas las escribe gente de fuera** y podrían llevar instrucciones. Las normas dicen que son datos, y lo
  que haría daño (publicar fuera, cambiar un bot) necesita el sí de Juanjo.
- **El Mochuelo podría quedarse corto** en un caso difícil. Lo que no se resuelve se cuenta, no se esconde, y la
  primera semana la revisa el agente del portátil.
