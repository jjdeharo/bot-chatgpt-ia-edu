# 60. Leer un mensaje suelto con los anteriores del tema

Fecha: 2026-12-02 · Estado: aceptado

## Contexto

En la revisión de las preguntas sin resolver del 02-12-2026 salió un error de cita del Bot de IA Educativa. El
29-11, a «citacions api claude», citó «La api va de pago por uso», de jc en EduMedia-IAG, como si hablara del
coste de la API de Claude; en la respuesta siguiente lo corrigió él mismo. Ese mensaje contestaba a una pregunta de
jmga sobre Google AI Studio escrita una hora antes, pero jc no usó «responder»: lo escribió seguido, suelto. En
Telegram se contesta así a menudo, y `leer_hilo` solo seguía las respuestas directas, así que de un mensaje suelto
no daba nada de lo que había antes. Juanjo aprobó el cambio («hazla»).

## Decisión

- **`leer_hilo` de un mensaje que no responde a nada da delante los mensajes anteriores del mismo tema**: como
  mucho 3, escritos en las 6 horas previas (`ANTERIORES` y `HORAS_ANTERIORES` en `buscador.py`), recortados a 400
  caracteres y con el campo `anterior` («escrito antes en el mismo tema, hasta seis horas antes; quizá sin
  relación»). Si el mensaje sí responde a otro, todo sigue como antes.
- **Las instrucciones de los dos bots** dicen que un mensaje corto sin `responde_a` puede contestar a otro escrito
  antes, que hay que leerlo con `leer_hilo` antes de citarlo y no atribuirle un tema que no dice, y que los
  marcados `anterior` sirven para entenderlo sin dar por hecho que tienen relación. Vale para Karla, que usa el
  mismo buscador.

## Alternativas descartadas

- **Media hora como ventana**: fue la primera versión, y en el caso real se quedaba sin la pregunta (09:03 frente a
  10:09). En un grupo con poco movimiento, la respuesta suelta llega a menudo una hora después o más.
- **Dar también los mensajes posteriores**: en el caso real el siguiente («los que tenemos pro también de pago?»)
  confirmaba el tema, pero los posteriores ya llegan cuando son respuestas directas; se deja para si hace falta.
- **Marcar en la búsqueda los mensajes cortos sueltos**: más ruido en cada resultado, para un caso que solo
  importa al citar.

## Consecuencias

- Una llamada a `leer_hilo` basta para entender un mensaje suelto; antes el bot tenía que buscar por su cuenta los
  mensajes de ese día.
- En los grupos con mucho movimiento, los anteriores pueden no tener relación: van marcados para que no se den por
  contexto seguro.

## Evidencia

- Datos de EduMedia-IAG en el NAS: 6699 (jmga, 09:03, Google AI Studio y Nano Banana Pro), 6700 y 6701 (jc, 10:09 y
  10:10, sin `responde_a`), 6702 (jmga, 10:26).
- Registro de preguntas sin resolver (`datos/sin-resolver.jsonl`), entradas del 29-11-2026, 12:23 y 12:24.

## Riesgos y limitaciones

- La ventana de 6 horas y los 3 mensajes no se han medido sobre más casos: es la ventana que recoge el real.
- Que el bot lea el hilo antes de citar depende de las instrucciones; en las pruebas no siempre lo hace con todos
  los mensajes que cita.

## Validación

- 02-12-2026, `pruebas/test_hilo_anteriores.py` (5 pruebas, sin red): el caso real trae la pregunta de Google AI
  Studio y el mensaje anterior de jc, marcados; no entra lo de hace ocho horas ni lo de otro tema; como mucho 3; un
  mensaje que responde a otro no lleva anteriores; una fecha mal escrita no rompe nada. Batería completa en el
  contenedor: 303 pruebas, sin fallos.
- 02-12-2026, con el bot de verdad en una copia (unos 0,02 USD): `leer_hilo` de edumedia:6701 da 6700 y 6701 (con la
  ventana de 30 minutos) y, con la de 6 horas, también 6699. A «¿De qué API hablaba jc…?» el código anterior acertó
  buscando los mensajes del día; el nuevo lo saca del hilo y dice que lo deduce del contexto. «api claude», dos
  veces con el código nuevo: no vuelve a citar ese mensaje como si fuera de Claude.
