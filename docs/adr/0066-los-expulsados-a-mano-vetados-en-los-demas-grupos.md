# 66. Los expulsados a mano, vetados en los demás grupos

Fecha: 2026-12-07 · Estado: aceptado · Ampliado el 2026-12-23 (las fotos de cuentas dormidas) y el
2026-12-25 (se borra lo de la última hora)

## Contexto

El 07-12-2026 Juanjo expulsó de ChatGPT-IA-edu a una cuenta que se había apuntado para anunciar su propia web como si
fuera un hallazgo. Había pasado la prueba de entrada (ADR 0065), no cumplía ninguna regla del antispam (ADR 0033) y
seguía dentro de Vibe Coding Educativo, donde también había puesto el anuncio. Preguntó si sería costoso «mantener una
lista de id para que uno que ha sido eliminado de un grupo como este último ya no le permita entrar en mis otros
grupos», y puso una condición: «No quiero que la lista crezca indefinidamente, le ponemos un límite de tiempo?».

## Decisión

1. **Solo lo que se expulsa a mano.** Cuenta la expulsión para siempre que hace una persona de la administración, la de
   cualquiera de los cuatro grupos. No cuentan las de los bots (el antispam, salvo
   las fotos de cuentas dormidas, y la prueba de entrada), las temporales ni
   las de cuentas eliminadas. El bot lo ve en los cambios de miembros que ya recibe (`chat_member`): quien administra
   expulsa como siempre.
2. **Seis meses.** Pasado ese tiempo, la cuenta se borra sola de la lista, y Telegram la readmite solo en los grupos de
   los que la sacó el veto, porque allí la expulsión lleva esa misma fecha de fin. En el grupo de origen sigue expulsada
   para siempre, que es lo que decidió quien la expulsó. Si se la vuelve a expulsar a mano de otro, el plazo empieza de
   nuevo.
3. **Fuera de los demás.** Si estaba en otro de los grupos, sale en menos de un minuto; si entra después, sale sin prueba
   y sin aviso de entrada; y si se hubiera colado, al escribir. Nunca un administrador.
4. **Se puede deshacer.** Juanjo recibe por privado cada veto y cada expulsión por veto, con «Deshacer», que la readmite
   en todos los grupos. Si un administrador la readmite a mano en el grupo de origen, el veto se acaba; si lo hace en
   otro, deja de valer solo en ese.
5. **Sin nombres.** `datos/vetados.json` guarda el id de la cuenta, la fecha, el grupo y el id de quien la expulsó. Lo
   comparten el Bot de IA Educativa y Karla, con un cerrojo para no pisarse (`scripts/vetos.py`).
6. **Se borra lo de la última hora** (25-12-2026). Al sacarla de otro grupo por el veto, el bot borra lo que escribió allí
   en la última hora, y el aviso a Juanjo dice cuántos mensajes han sido. Ese día una cuenta que llevaba meses en los
   grupos publicó en dos de ellos una estafa («el grupo se muda», con un botón a un bot ajeno). La expulsaron a mano de
   uno, el veto la sacó del otro a los diez segundos, pero allí el mensaje siguió a la vista cuatro minutos, hasta que
   Juanjo lo borró. Lo anterior a esa hora se queda: en una cuenta robada, son mensajes normales de su dueño.
7. **Las cuentas robadas que detecta el antispam no salen** (26-12-2026): se quedan sin poder escribir en los cuatro grupos, con
   la misma lista y el mismo plazo (`callada`; ADR 0033). «Deshacer» les devuelve el permiso en todos.

## Alternativas descartadas

- **Borrar todo lo suyo (`revoke_messages`)**: se perdería lo que escribió antes una persona de verdad a la que han
  robado la cuenta.
- **Apuntar también lo que expulsa el antispam**: del 03 al 07-12-2026 echó a 51 cuentas y a ninguna tuvo que echarla de
  un segundo grupo. Llenarían la lista (unas 13 al día) sin servir de nada, y las mismas reglas las quitarían igual.
  La excepción, desde el 23-12-2026, son las fotos sin texto de cuentas dormidas (ADR 0033): son pocas, y la del
  16-12-2026 mandó las suyas a los cuatro grupos en 35 segundos.
- **Expulsar de antemano de los cuatro grupos, sin mirar si están**: llenaría la lista de expulsados de cada grupo con
  cuentas que no han entrado nunca.
- **Sin caducidad**: la lista solo crecería.

## Consecuencias

- A quien se expulsa de un grupo por otro motivo se le borra también lo de la última hora en los demás, y «Deshacer» no lo
  recupera.
- Los mensajes recientes los recuerda el bot en memoria: si se reinicia entre el mensaje y la expulsión, ese no se borra.
- No gasta IA ni API, solo las llamadas normales a Telegram.
- Una expulsión de EduMedia-IAG, que administra Raül Torres, vale también en los otros tres, y al revés.
- Quien se cree otra cuenta tiene otro id y puede volver a entrar.
- Telegram contesta a veces «member not found» a `getChatMember` (ADR 0065): se toma por que no está en el grupo, y si
  estaba, sale al escribir.
- La lista no va en la copia diaria de IONOS: si se pierde, los expulsados siguen expulsados y solo se pierde el veto.

## Validación

`pruebas/test_antispam.py` (clase `Vetados`): lo que cuenta y lo que no, la entrada en otro grupo, los dos bots, los
administradores, «Deshacer», la readmisión a mano, la expulsión de dos grupos, la caducidad y la falta de red.
