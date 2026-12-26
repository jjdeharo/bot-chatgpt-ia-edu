# 33. Antispam de los grupos, sin IA

Fecha: 2026-11-07 · Estado: aceptado · Ampliado el 2026-11-25 (el tanteo «DD») y el 2026-12-04 (la reventa de créditos de API); ese día se retiró la ráfaga y se puso la del mismo texto repetido · Ampliado el 2026-12-23 (stickers y fotos sin texto) y el 2026-12-26 (el «chat que se muda» y las cuentas robadas, que se quedan sin escribir)

## Contexto

El 31-10-2026 se activó el antispam propio de Telegram en los cuatro grupos, contra los anuncios en
chino de cuentas recién llegadas que superan la verificación de AntiUserbotsBot. Una semana después,
el registro de administradores (que copia cada día memoria-telegram, `datos/registro-admin/`) no
recoge ni un borrado suyo, y el antispam seguía activado en los cuatro grupos (comprobado con
`channels.getFullChannel`, campo `antispam`). En esos días los administradores quitaron a mano unas
diez tandas de spam: anuncios en chino de reventa de cuentas de IA en Vibe Coding Educativo (las
mismas cuentas tres días seguidos), venta de suscripciones de ChatGPT y Gemini y una ráfaga de
flechas en ChatGPT-IA-edu y EduMedia-IAG, y anuncios en chino en eXeLearning. Las cuentas en chino
escribían primero «大家好» («hola a todos») y horas después el anuncio.

## Decisión

Juanjo aprobó el 07-11-2026 que los bots borren y expulsen solos, con una regla sin IA
(`scripts/antispam.py`). Lo hace el bot que administra cada grupo: el Bot de IA Educativa en
ChatGPT-IA-edu, Vibe Coding Educativo y EduMedia-IAG, y Karla bot en eXeLearning. Ese día se les dio
permiso de borrar mensajes y expulsar en los tres grupos donde no lo tenían (en EduMedia-IAG ya lo
tenía), sin cambiar el resto de sus permisos.

- **Mensajes.** Se quitan los de alguien nuevo (escribió por primera vez en el grupo hace menos de un día, según
  `datos/<grupo>/mensajes.jsonl`, y como mucho 3 mensajes) si el texto o su
  nombre van en chino, japonés, coreano o cirílico, si menciona dos bots o más, o si es solo la letra
  d («DD», «dd»), o si pone dos precios o más en forma de multiplicador («GPT x0.03») o remite en
  inglés a su perfil («check my profile», «see my bio»), o si manda tres veces el mismo texto, sticker
  o archivo, o un sticker de un paquete cuyo título va en esas escrituras. Hasta el 04-12-2026, también una ráfaga de más de 5 mensajes en un minuto de
  alguien que nunca había escrito (retirada: ver «Evidencia»).
- **Fotos de cuentas dormidas** (23-12-2026). Se quitan dos fotos o más sin texto en un minuto, si es lo único que ha
  mandado ese día quien nunca había escrito en el grupo o llevaba más de 90 días callado. Como suele ser la cuenta
  robada de una persona de verdad, solo se borran las fotos, no lo que escribió antes, y queda vetada en los demás
  grupos como si la hubieran expulsado a mano (ADR 0066); «Deshacer» quita también el veto.
- **«¡Nuestro chat se muda!»** (26-12-2026). Es la única regla que alcanza también a quien ya había escrito. Se quita el
  mensaje cuya vista previa abre una miniaplicación de un bot (`t.me/…?startapp=…`, en `link_preview_options.url`) sin que
  el enlace se lea en el texto. La cuenta suele ser robada: sale del grupo, no se borra lo que escribió antes y queda
  vetada en los demás (ADR 0066); «Deshacer» lo quita todo. Si el mensaje es reenviado, o solo mezcla letras cirílicas y
  latinas dentro de dos palabras o más, sin el botón, se borra y la persona se queda, porque puede estar avisando.
- **Las cuentas robadas no salen del grupo** (26-12-2026, versión 1.63.0). Juanjo no quiere perder a miembros antiguos: «bastaría con
  prohibirles escribir, sin echarlos». Se borra el mensaje y la cuenta se queda sin poder escribir en los cuatro grupos
  (`restrictChatMember`; en `vetados.json`, `callada`), hasta «Deshacer» o hasta que un administrador le devuelva el permiso
  en el grupo de origen. En los demás dura seis meses, como los vetos. En el grupo, y en el mismo tema, queda un aviso con el
  enlace a <https://chatgpt-ia-edu.github.io/recuperar-telegram/>. Desde la 1.63.1 cita a la persona (por su @usuario o, si no
  tiene, con una mención en su nombre): sigue en el grupo, así que Telegram le avisa, y sin citarla no sabía que iba por
  ella. Cada persona conserva su aviso; solo se sustituye el anterior de la misma. Se acepta que el grupo vea de quién es
  la cuenta: el mensaje retirado ya había salido con su nombre. Desde la 1.63.2 dice
  también que no podrá escribir hasta que siga los pasos de la página y escriba al administrador (con enlace a Juanjo, sin
  mencionarlo, para que no le llegue una notificación por cada aviso). Vale para el
  botón, salvo que la cuenta haya entrado en el último día, y para las fotos, si había escrito antes; las demás salen, como
  hasta ahora. No se exige haber escrito para el botón porque varias de las cuentas del 25 y 26-12-2026 eran de miembros que
  no lo habían hecho. Riesgo aceptado: mientras no se recupera, quien la ha robado sigue viendo el grupo, que es público, y
  puede escribir en privado a sus miembros. Una expulsión a mano sigue siendo una expulsión en todos (ADR 0066).
- **Entradas.** Quien entra con el nombre en esas escrituras sale en el momento, aunque no haya
  escrito, salvo que ya hubiera escrito antes en el grupo. Es lo que hacía Juanjo a mano: «los que
  tienen nombres en chino o cirílico los borro directamente y los marco como spam, aunque no hayan
  escrito nada». Marcarlos como spam no lo puede hacer un bot.
- **Nunca** a un administrador, a un bot ni a un mensaje enviado en nombre de un canal.
- **Expulsión** con `banChatMember` y `revoke_messages`, que borra también lo demás que hubiera
  escrito en el grupo.
- **Aviso** a Juanjo por privado, del bot que actúa: grupo, persona, motivo y el mensaje, con un
  botón «Deshacer» que solo él puede usar (firmado con el token, como los demás botones que borran,
  ADR 0020) y que la vuelve a admitir. Los mensajes borrados no vuelven.

## Alternativas descartadas

- **Esperar al antispam de Telegram**: una semana sin actuar en ningún caso.
- **Una mención a un bot como señal**: en la historia de los grupos, cinco primeros mensajes
  legítimos lo hacían («/donate@AntiUserbotsBot», «@askplexbot»). El spam con un solo bot llevaba
  además texto en chino.
- **Avisar en AdminsChatGPT**: es un grupo de 2023 con tres personas, sin mensajes desde diciembre
  de 2023.
- **Clasificar con IA**: coste por mensaje y nada que una regla fija no resuelva en estos casos.

## Consecuencias

- Uno o dos avisos al día a Juanjo, según lo visto en la semana del 31-10.
- El bot ve todos los mensajes de los grupos porque es administrador; los mensajes vistos y los expulsados, solo en
  memoria. Desde el 04-12-2026 apunta en `datos/antispam-reglas.jsonl` qué regla actúa, cuándo y en qué grupo, sin
  nada de la persona, para la revisión semanal del spam que hace el Mochuelo (ADR 0064), que propone las reglas
  nuevas y la retirada de las que llevan más de 90 días sin actuar.
- Desde el 04-12-2026, a quien entra por primera vez y no sale por su nombre lo verifica el propio bot, en lugar de
  AntiUserbotsBot (ADR 0065).

## Evidencia

- Registro de administradores del 29-10 al 06-11-2026 (585 acciones): ninguna de la cuenta de
  antispam de Telegram; las tandas de spam citadas, borradas por Juanjo, Raül Torres, Manel Soengas y
  Cristina.
- La regla, pasada por los cuatro primeros mensajes de cada autor de toda la historia de los grupos
  (unos 2.900 autores): el texto no da ningún falso positivo; el nombre, cinco casos de cuatro
  personas legítimas (dos nombres en chino o japonés, uno en caracteres japoneses decorativos y
  «Антон», que preguntaba en castellano por eXeLearning en 2024). Si entraran hoy, saldrían, como
  con el criterio de Juanjo; el botón «Deshacer» lo corrige.
- Del spam de la semana que tenía texto, la regla quita todo el que va en chino o con varios bots;
  no quita la venta de suscripciones de «Red de Ingenieros» (nombre con letras decorativas
  latinas, texto en castellano) ni, por el texto, las flechas, que se pensó que caerían por la ráfaga.
- **El tanteo «DD»** (añadido el 25-11-2026, aprobado por Juanjo ese día). Del 23 al 25-11-2026, una
  red de cuentas entró en Vibe Coding Educativo y eXeLearning, pasó la verificación de
  AntiUserbotsBot y, horas después, escribió solo «DD» o «dd», a veces dos veces, para comprobar si ya
  podía escribir antes del anuncio. Las que tenían el nombre en chino («水/果/機/📱專/賣/…») las quitó
  el bot por el nombre; las de nombre latino sin sentido, sin foto ni usuario («Hgd Gg», «Bn Ggh»,
  «Tsvji Gsdbo», «Ali's Nn»), las quitó Juanjo a mano (registro de administradores de esos días).
  En los cuatro primeros mensajes de cada autor de toda la historia de los grupos no hay ningún
  mensaje hecho solo de la letra d. Los mensajes cortos legítimos sí abundan («Ok», «Sí», «hi»,
  «Yo», «/», emojis), por eso la regla no se amplía a cualquier texto corto.
- **La reventa de créditos de API** (añadido el 04-12-2026, aprobado por Juanjo ese día). El 3 y el
  4-12-2026 se colaron cinco veces el mismo anuncio en inglés («💰 GPT x0.03 · stable ~1s first
  token… 🎁 Free test credit on signup — check my profile for the link»), tres en ChatGPT-IA-edu y
  dos en Vibe Coding Educativo, de cuentas con nombre latino («Amanda Thompson», «Susan Thompson»)
  que entraban, pasaban la verificación de AntiUserbotsBot y publicaban a los 30 segundos. Los quitó
  Juanjo a mano (registro de administradores de Telegram de esos dos días). La regla, pasada por los
  77.125 mensajes de los cuatro grupos: ningún primer mensaje (los cuatro primeros de cada autor) la
  cumple; en todos los mensajes, tres coincidencias de gente que ya había escrito antes («a x2 x3 y
  x5 de su precio», «5MB x 2 que 300MB x 2», una lista de Juanjo), que la regla no toca. «Mi perfil»
  en castellano se dejó fuera: lo escribió en 2024, en su primer mensaje, alguien que preguntaba por
  la GPT Store.
- **La ráfaga, retirada** (04-12-2026, a petición de Juanjo). Del 07-11 al 04-12-2026 no actuó ninguna vez
  (registro de administradores). Las flechas que la motivaron («J G», ChatGPT-IA-edu, 02-11-2026) eran 8 mensajes
  en 8 minutos, como mucho dos por minuto: no la habrían cumplido. Bajarla a 4 mensajes no sirve: en un minuto
  tampoco las habría pillado, y la historia de los grupos tiene 62 autores legítimos con 4 mensajes en un minuto al
  empezar (109 en tres minutos, 129 en cinco). Ninguna cuenta nueva ha repetido el mismo texto tres veces en sus
  primeros 15 minutos.
- **El mismo texto tres veces** (04-12-2026, aprobado por Juanjo ese día): sustituye a la ráfaga. En los cuatro
  primeros mensajes de cada autor de toda la historia de los grupos, nadie repite el mismo texto tres veces
  (comparado sin mayúsculas ni espacios de más); las flechas de «J G» (02-11-2026) y el enlace de Facebook de «Mente
  productiva» (11-11-2026), quitados a mano, sí. Los mensajes sin texto (fotos) no cuentan.
- **Stickers y fotos sin texto** (añadido el 23-12-2026, aprobado por Juanjo ese día). Esa madrugada se colaron dos
  cuentas en eXeLearning que no escribieron ni una palabra. Una, de nombre latino y recién entrada, mandó 16 veces el
  mismo sticker, cada 13 minutos: un anuncio en chino de apuestas, con el reclamo también en el título del paquete
  («加.入.足.球.群👉 @…»), que la API de bots da con `getStickerSet`. La otra, dentro desde 2023 y con un solo mensaje, mandó
  dos fotos en 13 segundos: un falso casino de criptomonedas con la cara de MrBeast. Dos fotos o tres, sin texto y seguidas,
  mandaron también cuentas antiguas el 26-11 (ChatGPT-IA-edu), el 16-12 (la misma en los cuatro grupos en 35 segundos)
  y el 19-12-2026 (ChatGPT-IA-edu); de esas no se conservan las imágenes.
  Medido en la historia de los cuatro grupos (80.749 mensajes, unos 2.900 autores): de los 33 stickers mandados entre los
  cuatro primeros mensajes de alguien, ninguno de los 31 cuyo paquete aún existe tiene el título en esas escrituras; nadie
  ha mandado tres veces el mismo archivo en sus diez primeros mensajes; y dos fotos seguidas sin texto de quien nunca
  había escrito o llevaba 90 días callado, una persona (eXeLearning, 08-06-2019). Con 30 días serían dos.
- **Quién es nuevo** (corregido el 23-12-2026). El índice recoge lo escrito en 15 minutos y el bot lo lee cada hora: al
  mirar solo si la persona estaba en él, dejaba de ser nueva alrededor de una hora después de su primer mensaje, y la
  regla del mismo texto no alcanzaba a quien espacia los envíos. Ahora lo es durante un día y hasta tres mensajes.
- **El «chat que se muda»** (26-12-2026, a petición de Juanjo: «Impide que esto vuelva a suceder»). Entre el 25-12 a las
  13:09 y el 26-12 a las 9:35 llegó a los cuatro grupos, primero en inglés y después en castellano, desde cuentas de
  miembros: al menos diez cuentas. La regla de la escritura quitó las de quien no había escrito nunca; las de quien ya había
  participado las quitaron a mano los administradores. Los mensajes borrados que conserva el registro de administradores
  llevan todos un botón de miniaplicación, de ocho bots distintos, sin el enlace en el texto, y el nombre del grupo cifrado en
  `startapp`. Que sirva para robar la cuenta de quien lo pulsa es lo que explica que se propague, pero no se ha abierto
  para comprobarlo. Que la API de bots entrega ese enlace oculto se comprobó con un mensaje de prueba. De los 80.929
  mensajes de la historia de los grupos, dos mezclan los dos alfabetos en una palabra: los dos son de este ataque.
- `pruebas/test_antispam.py`, con esos casos.

## Riesgos y limitaciones

- Quien escribe en un idioma con esas escrituras sin haber escrito antes sale del grupo. No ha
  pasado en la historia de los grupos.
- Una sola foto sin texto de una cuenta dormida no se quita: también lo hace gente de verdad.
- Un paquete de stickers legítimo con el título en japonés o chino, mandado por alguien nuevo, lo haría salir. No ha
  pasado en la historia de los grupos; «Deshacer» lo corrige.
- Si falta `mensajes.jsonl`, el bot no actúa: sin saber quién ha escrito, no puede saber quién es
  nuevo.
- Lo que no sea chino, japonés, coreano, cirílico, varios bots, el tanteo «DD», la reventa de
  créditos con multiplicadores, la remisión al perfil o el mismo texto tres veces sigue llegando. Si la red cambia de tanteo, hará falta otra regla.

## Validación

Las pruebas automáticas y, en producción, los avisos a Juanjo y el registro de administradores de
las semanas siguientes.
