# 65. La verificación de quien entra, sin AntiUserbotsBot

Fecha: 2026-12-04 · Estado: aceptado

## Contexto

Desde antes de los bots propios, a quien entra en los grupos lo verificaba AntiUserbotsBot, un bot de un tercero
(@GoRhY) con permisos de administrador. El 02-12-2026 publicó en ChatGPT-IA-edu un anuncio de su versión de pago. El
04-12-2026 Juanjo preguntó si sería caro que lo hicieran los bots propios y, tras ver las alternativas, decidió que sí,
con este orden: primero la regla del nombre del antispam (ADR 0033), después la prueba y, para quien la pasa, las
reglas de los mensajes.

Lo que hacía AntiUserbotsBot se midió ese día en el registro de administradores de ChatGPT-IA-edu y Vibe Coding
Educativo (las 48 horas que guarda Telegram, unas cuarenta entradas):

- al segundo de entrar, quitaba el permiso de escribir sin fecha de fin y ponía un botón;
- a quien pulsaba le devolvía el permiso (entre 4 y 22 segundos después de entrar);
- a quien no pulsaba lo expulsaba a los 85-124 segundos con una expulsión de 30 segundos, pasados los cuales podía
  volver a entrar (Telegram toma por definitiva la de menos de 30 segundos);
- a alguna cuenta la expulsaba para siempre nada más entrar, por una lista suya que no se puede copiar.

## Alternativas descartadas

- **Solicitud de entrada y prueba por privado** (el grupo pide aprobar a quien entra): quien no conoce el sistema
  puede no ver el mensaje privado y quedarse sin entrar (Juanjo).
- **Sin prueba, limitando enlaces e imágenes las primeras horas**: no quita el spam y deja entrar a los programas que
  leen el grupo para llevarse mensajes y direcciones (Juanjo).
- **Un solo botón, como AntiUserbotsBot**: elegir entre cuatro emoticonos le cuesta a una persona el mismo toque y a
  un programa automático más que pulsar el único botón que hay.

## Decisión

En `scripts/antispam.py`, que comparten el Bot de IA Educativa y Karla:

1. Quien entra y ya había escrito en el grupo no pasa nada.
2. Si su nombre va en chino, japonés, coreano o cirílico, sale para siempre, como hasta ahora (ADR 0033). Desde la
   1.42.0, lo mismo si la descripción de su perfil (la «bio», que el bot lee con `getChat` sin coste) va en esas
   escrituras o vende créditos de API: las mismas reglas que el nombre y los mensajes, sin criterios nuevos. Lo pidió
   Juanjo el 04-12-2026 («se ve que son spam mirando su perfil, se podría usar para expulsarlos antes de que
   escriban?»). Medido ese día en 420 miembros de ChatGPT-IA-edu, VCE y eXeLearning: 62 con descripción y 4 que
   cumplían alguna regla, las cuatro cuentas de reventa de API («卡网», «中转站», «源头» con enlaces a sus canales);
   ninguna persona de verdad. La foto, que no tenga descripción o el nombre de usuario (nombre, apellido y cuatro
   cifras) se descartaron: los tienen también muchos miembros de verdad (15 con ese tipo de usuario). El aviso a Juanjo
   cita la descripción, para juzgarla antes de pulsar «Deshacer».
3. Si no, el bot le quita el permiso de escribir y le pide en el grupo, mencionándole, que pulse uno de doce
   emoticonos con nombre («pulsa el gato»), entre cuatro botones, antes de dos minutos.
4. Si acierta, se le devuelven los permisos del grupo y se borra la pregunta. Si falla o no contesta, sale del grupo
   35 segundos (cinco de margen sobre el mínimo de Telegram) y puede volver a intentarlo. El plazo se mira en cada
   vuelta del bucle de los bots, que espera hasta 50 segundos a Telegram: en la práctica, entre dos y tres minutos.
5. Solo puede contestar quien entró; a otra persona que pulse se le dice que la prueba no es para ella.
6. Quien entra ya limitado por un administrador no se toca: al acertar, devolverle los permisos se los quitaría.
7. Lo pendiente se guarda en `datos/<grupo>/verificacion-pendientes.json`, para que un reinicio no deje a nadie sin
   poder escribir: al volver, quien se pasó de plazo sale 35 segundos y puede volver a entrar. El resultado de cada
   prueba va a `datos/verificacion.jsonl` (fecha, grupo y resultado), sin nombre ni id.
8. Las reglas de los mensajes siguen igual para quien pasa la prueba.
9. El aviso de Telegram «se unió al grupo» se queda si la persona pasa la prueba o no la necesita (ya había escrito),
   y se borra si falla, no contesta, se va a medias o sale por el antispam, también si el aviso llega después del
   resultado o el bot se reinicia entre medias (se guarda con lo pendiente). El de quien la pasa se guarda un día, y
   si el antispam le echa en ese tiempo, se borra también (1.41.4: el 04-12-2026 una cuenta pasó la prueba y a los
   18 segundos anunció reventa de créditos de API; su aviso se quedó y lo tuvo que quitar Juanjo a mano). Así el grupo ve quién entra, sin rastro
   de las cuentas de spam. En la 1.41.2 se borraba siempre, como hacía AntiUserbotsBot; Juanjo lo echó en falta
   («no sale que la persona se ha apuntado») y eligió que se quedara solo para quien pasa la prueba (1.41.3). Donde
   sigue AntiUserbotsBot, el aviso lo gestiona él.

Se aplica en cada grupo donde ya no está AntiUserbotsBot, para que nadie tenga que pasar dos pruebas: al entrar
alguien, el bot mira si AntiUserbotsBot sigue de administrador en el grupo (una vez cada 10 minutos, y otra vez en cuanto ve que entra
o sale). Si Telegram no contesta, da por que sigue: mejor una entrada sin prueba que dos pruebas. AntiUserbotsBot
salió el 04-12-2026 de ChatGPT-IA-edu, Vibe Coding Educativo y eXeLearning. En EduMedia-IAG lo hizo administrador
Raül Torres y la cuenta de Juanjo no puede quitárselo: allí sigue hasta que Raül lo quite, y entonces el bot empieza a
verificar solo, sin tocar nada (Juanjo pidió que fuera así: «sin tener que decírtelo»; versión 1.41.1). Lo que cuenta es
que sea administrador, no que esté dentro: sin ese cargo no puede limitar ni echar a nadie. El 06-12-2026 Raül se lo
quitó en EduMedia-IAG pero lo dejó como miembro, y el bot, que solo miraba si estaba dentro, no empezó a verificar;
desde la 1.42.1 mira el cargo.

## Consecuencias

- Un servicio ajeno menos con permisos de administrador, y sin sus anuncios.
- No gasta IA ni API: es un programa normal.
- Si el NAS se cae, nadie verifica a quien entra en ese rato: entra sin prueba, como si no hubiera verificación, y
  las reglas de los mensajes siguen valiendo cuando vuelve.
- La lista de cuentas que AntiUserbotsBot echaba para siempre al entrar se pierde; contra eso están las reglas del
  ADR 0033 y la revisión semanal del ADR 0064.
- La regla de la entrada y la verificación ya no actúan dos veces sobre la misma cuenta: hasta ahora, cuando el bot
  echaba a alguien por el nombre, AntiUserbotsBot le quitaba el permiso de escribir en el mismo segundo, y ese cambio
  llegaba al bot como una entrada nueva y lo volvía a echar (las expulsiones dobles del registro de administradores).

## Validación

`pruebas/test_antispam.py` (clase `Verificacion`): pregunta y permisos, acierto, fallo y duración de la expulsión,
plazo vencido, el aviso de entrada (se queda o se borra según el resultado), otra persona que pulsa, quien se va a medias, el cambio que hace el propio bot, reinicio, quien ya
había escrito, quien entra limitado, EduMedia-IAG, nombre cirílico sin prueba y una sola expulsión, y el registro de
resultados sin datos de la persona. Pendiente de comprobar con las primeras entradas reales tras el despliegue.
