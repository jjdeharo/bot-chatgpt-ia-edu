# 84. Karla da el contacto de quien avisa, con su permiso, y le cuenta las correcciones propuestas

Fecha: 2027-01-02 · Estado: aceptado

## Contexto

Ernesto Serrano, del equipo de eXeLearning, pidió dos cosas para las incidencias que abre Karla (ADR 0010):
https://github.com/jjdeharo/bot-chatgpt-ia-edu/issues/1

1. Poder preguntar a quien avisó, que a menudo no tiene cuenta de GitHub: que la incidencia lleve su usuario de
   Telegram, solo si lo autoriza.
2. Que esa persona se entere de los cambios. Las respuestas y el cierre ya se los cuenta Karla desde el ADR 0021;
   faltaba avisar cuando se propone una corrección.

Juanjo encargó las dos el 02-01-2027, con la condición de que el permiso explique que el usuario queda visible en
GitHub y de que se pueda retirar después.

## Decisión

- **El contacto se pregunta aparte, después de enviar el aviso**, y solo a quien tiene usuario de Telegram. El mensaje
  dice qué se publica, que lo ve cualquiera y que quitarlo no borra lo que otros ya hayan visto o recibido por correo.
  Sin pulsar «Sí» no se publica nada, y el borrador sigue sin llevar ningún dato de la persona.
- **Va en un comentario de eXeKarlaBot, no en el texto de la incidencia.** Un comentario se borra del todo; del texto,
  el usuario quedaría en el historial de cambios, que es público.
- **Como enlace `https://t.me/usuario`, sin arroba**: en GitHub, `@usuario` avisaría a otra persona con ese nombre.
- **Se quita con un botón** que queda en el chat. Lleva una firma (HMAC con la clave del bot) de la persona y del
  comentario, así que solo le sirve a ella y no hay que guardar de quién es cada comentario.
- **Las correcciones propuestas** se miran en la misma vuelta de 15 minutos que lo demás, para quien pidió que se le
  avisara. Cuentan las que GitHub da como las que resuelven la incidencia (`closedByPullRequestsReferences`), no las
  que solo la nombran, ni los borradores. Cada una se avisa una vez, y se dice que aún no está en el programa.

## Alternativas descartadas

- Un tercer botón en el borrador («Enviar con mi usuario»): mezcla dos decisiones en un mensaje que ya es largo.
- Guardar en el NAS qué comentario es de quién: un dato personal más, que la firma evita.
- Seguir una incidencia después de cerrada, por si se reabre: el permiso dice «hasta que se cierre».

## Consecuencias

- Una llamada más a GitHub por incidencia seguida y vuelta; son pocas.
- Quien ya seguía una incidencia recibe también sus correcciones, incluidas las que estuvieran abiertas.
- Si la clave del bot de Telegram cambia, los botones de quitar anteriores dejan de valer y hay que borrar el
  comentario a mano con la cuenta eXeKarlaBot.

## Evidencia

- El 02-01-2027, `closedByPullRequestsReferences` daba para la incidencia exelearning#2929, abierta por Karla, la
  corrección propuesta #2953, y ninguna para la #2821.

## Validación

- `pruebas/test_revision.py`: no se publica sin el «Sí», el botón de otra persona no sirve, quitarlo borra el
  comentario, la corrección se avisa una vez y el comentario del contacto no se le cuenta a la propia persona.
- Publicar y borrar el comentario, con la cuenta de Karla, en `eXeKarlaBot/pruebas`.
- Pendiente de ver en uso: el primer permiso real.
