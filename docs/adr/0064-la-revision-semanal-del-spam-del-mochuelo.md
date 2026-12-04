# 64. La revisión semanal del spam, del Mochuelo

Fecha: 2026-12-04 · Estado: aceptado

## Contexto

El antispam de los bots (ADR 0033) se ha ido ampliando a mano, cada vez que Juanjo veía que se colaba una tanda nueva:
el tanteo «DD» el 25-11-2026 y la reventa de créditos de API el 04-12-2026. Ese día, después de añadir la segunda,
pidió una revisión de todo lo que los administradores habían quitado a mano y, a la vista del resultado, que se hiciera
sola cada cierto tiempo: «esta revisión la podrías hacer tu cada x tiempo? que la haga el mochuelo». Y añadió: «reglas
que hace mucho que ya no se aplican habría que eliminarlas y añadir las nuevas».

Para lo segundo faltaba un dato: el antispam solo escribía cada expulsión en la salida del contenedor, que se pierde
al recrearlo, así que no se sabía cuándo había actuado cada regla.

## Decisión

- **El antispam apunta qué regla actúa**, en `datos/antispam-reglas.jsonl`: fecha, grupo y regla (las claves de
  `REGLAS` en `scripts/antispam.py`), sin nombre ni id de la persona. El registro se rellenó el 04-12-2026 con lo que
  los bots quitaron desde el 07-11-2026, reconstruido con el registro de administradores.
- **`nas/spam.py`** lee el registro de administradores que memoria-telegram copia cada noche y saca las cuentas que
  un administrador de carne y hueso quitó a mano, con lo que escribieron y si el antispam de hoy ya las quitaría;
  cuenta cuántas veces actúa cada regla; y prueba una regla candidata contra la historia de los cuatro grupos
  (`spam.py probar`). Lo que se le quita a quien ya había escrito cinco mensajes o más es moderación, no spam, y no
  cuenta.
- **El cartero de Vilamussol la convoca** los miércoles desde las 11 (el martes es el de las preguntas sin resolver),
  si hay al menos una cuenta quitada a mano sin revisar o, cada cuatro semanas, alguna regla que se pueda retirar
  (ADR de vilamussol). Sin agua normal, se deja para la semana siguiente.
- **El Mochuelo la hace** siguiendo `nas/NORMAS-spam.md`: clasifica cada cuenta, propone una regla nueva solo si el
  patrón se repite, una regla fija lo distingue y `spam.py probar` no da ningún falso positivo en los primeros
  mensajes de cada autor; y propone retirar las reglas que llevan más de 90 días sin actuar. Nada se aplica sin el sí
  de Juanjo; si dice que una regla se quede, no se vuelve a proponer en seis meses (`spam.py mantener`). Solo le
  escribe cuando hay algo que decidir. Los casos sueltos esperan en `docs/spam-aprendido.md`.

## Alternativas descartadas

- **Que lo siga revisando Juanjo cuando lo vea**: es lo que había, y el spam se quitaba a mano varios días antes de
  que nadie preguntara si se podía evitar.
- **Clasificar con IA los mensajes de los grupos**: descartado en el ADR 0033 por el coste de API por mensaje. La
  revisión semanal sí usa IA, pero la del Mochuelo, que gasta de la suscripción, una vez por semana y solo si hay algo.
- **Retirar las reglas solas al cumplir 90 días**: una regla que no actúa puede ser la que ha hecho que esa red deje
  de intentarlo; la decisión es de Juanjo, con el dato delante.

## Consecuencias

- El antispam escribe en disco una línea por expulsión (unas 70 en el primer mes), sin datos de la persona.
- El Mochuelo gasta de la suscripción una vez por semana como mucho, y nada las semanas en que nadie quita spam a
  mano.
- Las reglas que se añaden o se retiran siguen documentándose en el ADR 0033.

## Evidencia

- Revisión del 04-12-2026 (la que dio pie a esto) con el registro de administradores del 29-10 al 04-12-2026: desde el
  07-11, lo quitado a mano a cuentas nuevas era, salvo cuatro casos sueltos, lo que el antispam de hoy ya quita (el
  «DD», la reventa de créditos); los casos sueltos, en `docs/spam-aprendido.md`.
- Uso de cada regla del 07-11 al 04-12-2026, reconstruido del registro de administradores: expulsión al entrar con el
  nombre en chino o cirílico, 47; «DD», 12; texto en esas escrituras, 7; varios bots, 3; nombre al escribir, 2;
  ráfaga, 0 (retirada ese mismo día, ADR 0033).
- `pruebas/test_spam.py` y las dos pruebas nuevas de `pruebas/test_antispam.py`.

## Riesgos y limitaciones

- El registro de administradores se copia una vez al día: lo quitado después de la última copia entra en la
  revisión siguiente.
- Una expulsión sin mensajes no deja el nombre de la cuenta en el registro: esas cuentas solo se cuentan.
- Las expulsiones al entrar reconstruidas antes del 04-12-2026 se distinguen de las de «nombre» porque solo se borró
  el aviso de entrada; dos expulsiones de cuentas sin nombre quedaron como «otra».

## Validación

Las pruebas automáticas y, en producción, la primera revisión que convoque el cartero: su informe en
`/volume1/docker/bot-chatgpt-ia-edu/revisiones/spam-AAAA-MM-DD.md`.
