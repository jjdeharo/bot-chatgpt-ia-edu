# 51. El gorro de Papá Noel en las vacaciones de Navidad

Fecha: 2026-11-21 · Estado: aceptado

## Contexto

Otros años Juanjo ponía a mano una foto con gorro de Papá Noel en ChatGPT-IA-edu y Vibe Coding Educativo: el
22-12-2025 la puso y el 7-1-2026 volvió a la de siempre (las dos siguen en el historial de fotos de cada grupo).
El 21-11-2026 pidió lo mismo, también para los bots y para Tiza y Algoritmo en el diario, desde que empiezan las
vacaciones de Navidad hasta Reyes. Aprobó las imágenes ese día y pidió mejorar la de Karla.

## Decisión

- **Fechas**: desde el 21 de diciembre a las 6:50, el último día de clase, hasta el 8 de enero a las 6:50, cuando
  vuelven las clases: las vacaciones escolares de Cataluña del curso 2026-27 son del 22-12 al 7-1 (Orden EDF/66/2026).
  Las 6:50 son la hora en que sale el diario, que ese mismo número pone y quita el gorro a Tiza y Algoritmo (ADR 0097
  del diario): así todo cambia a la vez, con la pasada del bucle siguiente (hasta un cuarto de hora después). Juanjo,
  01-12-2026: primero lo adelantó al 21 a las 10:00 y después pidió «que todos los gorros se pongan a la misma hora
  del diario», y quitarlo el 8 y no el 7, que aún es de vacaciones (antes, del 22-12 al 6-1 por días). Se repite
  cada año. `--fecha` admite la hora (`2026-12-21T06:50`) para simularlo.
- **Qué cambia**: las fotos del Bot de IA Educativa y de Karla bot, y las de ChatGPT-IA-edu y Vibe Coding
  Educativo (las del año pasado), y la de EduMedia-IAG: su logotipo con el gorro de `gorro.py`, que aprobó Raül
  Torres, su creador, el 01-12-2026 (la cuenta de Juanjo puede cambiar la información del grupo, comprobado el
  30-11). El grupo de eXeLearning lleva el logo oficial del proyecto y no se toca.
- **Una foto que se añade fuera de Navidad** (EduMedia-IAG, el 01-12-2026) solo se apunta en el estado como
  «quitado», sin subirla: volver a poner la foto de siempre haría salir en el grupo el aviso de «foto cambiada».
  Probado con el estado del NAS de ese día: el 01-12 la apunta sin tocar nada y el 21-12 a las 6:50 pondría el gorro en las cinco.
- **Quién lo hace**: `scripts/navidad.py`, en cada pasada de `nas/bucle.sh`. Guarda en
  `datos/navidad-estado.json` cómo quedó cada foto y solo actúa al cambiar; si una falla, la reintenta en la
  pasada siguiente sin volver a subir las demás, para no repetir el aviso de «foto cambiada» en los grupos.
  Juanjo recibe del bot, por privado, lo que ha cambiado y, una vez al día como mucho, lo que no.
- **Cómo**: los bots, con `setMyProfilePhoto` de la API de bots. Los grupos, con la cuenta de Juanjo (la sesión
  de `exportar.py`), como lo hacía él: el bot no tiene en esos dos grupos el permiso de cambiar la información.
- **Los dibujos**: un gorro en SVG (`imagen/navidad/gorro.py`) sobre el original del bot; el de Karla, con
  volumen y sombra (`gorro3d.py`), porque el plano se veía pegado sobre su dibujo en 3D (Juanjo: «el de karla
  intenta arreglarlo un poco»).

## Evidencia y validación

- `navidad.py --fecha F --simular` con el 21-11, 21-12, 22-12, 6-1 y 7-1: pone el gorro solo del 22-12 al 6-1.
- Las dos llamadas de los bots se probaron con las fotos de siempre. `setMyProfilePhoto` **sustituye** la foto
  (el bot sigue con una) y `removeMyProfilePhoto` la quita sin volver a la anterior: el 21-11, al deshacer la
  prueba con esta última, los dos bots se quedaron sin foto aproximadamente un minuto hasta que se les volvió a poner. Para
  volver a la de siempre, se pone la de siempre; nunca `removeMyProfilePhoto`.
- La cuenta de Juanjo es creadora de los dos grupos (`change_info`), comprobado con la sesión del contenedor.
  El cambio de foto de los grupos no se probó de verdad, para no dejar un aviso en grupos de cientos de
  personas: se verá el 22-12, y si falla avisa el bot.

## Karla, antes que los demás (01-12-2026)

Juanjo pidió a las 21:40 del 1 de diciembre «ponle el gorrito ya a karla en telegram». `ADELANTOS` en `scripts/navidad.py` le da a una foto su propia hora de inicio: Karla bot lleva el gorro desde entonces, y se le quita con todos el 8 de enero a las 6:50. La decisión pasa a ser foto por foto (`lleva_gorro`), así que el resto sigue igual: el Bot de IA Educativa y los grupos, del 21 de diciembre a las 6:50 al 8 de enero a las 6:50. Comprobado con las fechas límite: a las 21:00 del 1 de diciembre, nadie; a las 21:41, solo Karla; el 21 de diciembre a las 6:50, todos; el 8 de enero a las 6:50, nadie.

## Todos, desde el primer balance del diario (13-12-2026)

Juanjo pidió el 13-12-2026, el día del primer balance del año en el diario: «como hoy empiezan los especiales pon el
espumillon y los gorros de papa noel en el diario hoy, también en los grupos». El Bot de IA Educativa y las fotos de
ChatGPT-IA-edu, Vibe Coding Educativo y EduMedia-IAG pasan a `ADELANTOS` desde el 13 de diciembre de 2026 a las 8:00,
y se les quita con todos el 8 de enero a las 6:50. El diario lo adelanta igual (ADR 0097 del diario). Comprobado con
las fechas límite: el 13-12 a las 7:59, solo Karla; a las 8:10, los cinco; el 8-1-2027 a las 6:51, nadie; en 2027,
otra vez del 21 de diciembre.
