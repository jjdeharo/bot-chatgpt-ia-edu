# 77. Vera mira si sobra lo que va a decir

Fecha: 2026-12-27 · Estado: aceptado; corrige el [76](0076-vera-responde-a-quien-le-explica-algo.md)

## Contexto

Con el ADR 0076 recién puesto, Vera contestó cinco veces a Juanjo en 26 minutos: cada explicación suya provocaba otra respuesta con otra pega. Podía
callar y no lo hizo nunca. Se le propuso un máximo de dos respuestas, y él pidió otra cosa: «en lugar de aplicar límites, ¿se puede autorregular? igual que tú lo
ves que son demasiados mensajes, no se le podría hacer que vea cuándo puede empezar a ser molesto?».

## Decisión

- **Escribir y decidir si se publica son dos pasos.** A quien se le pide que conteste siempre encuentra algo que decir. Antes de publicar, otra consulta
  (`SOBRA`, con Sonnet) lee la conversación entera, con las horas y el borrador, como alguien del grupo, y contesta a una pregunta: si este mensaje no
  saliera, ¿alguien lo echaría en falta?
- **No hay un número de respuestas.** Cuanto más ha hablado, más tiene que aportar lo siguiente. El tope de gasto sigue siendo el freno último.
- **Sale siempre** la primera respuesta a una persona en una conversación, y lo que contesta a un mensaje con una pregunta (signo de interrogación, sin IA).
- **Si sobra, se queda en el emoticono**, y lo que de verdad no sepa va a su cuaderno para investigarlo otro día. Si el paso falla, también calla.
- **Lee la libreta de lecciones**: si se pasa o se queda corta, Juanjo se lo dice por privado.
- La conversación se sigue hasta su primer mensaje. Antes se cortaba a los diez, y una larga parecía otra nueva.

## Alternativas descartadas

- Un máximo de respuestas: corta igual la conversación que cansa y la que ayuda a alguien.
- Pedirle en sus normas que no sea pesada: ya podía callar y no lo hacía.

## Validación

- `pruebas/test_vera.py`, `test_mira_si_sobra_lo_que_va_a_decir` y `test_una_conversacion_larga_sigue_siendo_la_misma`.
- 27-12-2026, en el NAS con el modelo de verdad, once casos y cuatro veces cada uno, siempre con el mismo resultado. De la conversación de ese día deja la primera (no
  pasa por aquí) y la segunda, que respondía a una objeción con un dato nuevo, y calla las otras tres. En siete conversaciones inventadas contesta a quien sigue atascado,
  a quien va a perder trabajo, a quien pide algo y a quien la rebate con razón, y calla ante quien cierra el tema. Unos 0,007 $ cada consulta.
- **Falta verlo en el grupo.**

## Riesgos

- Que se quede muda cuando convenía seguir, o que deje pasar de más. Cada decisión queda en el registro con su motivo («sale» o «se lo calla»).
