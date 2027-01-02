# Registro de cambios

Las versiones siguen a los bots en marcha, no a los datos. La etiqueta de git y `bot.VERSION` llevan el mismo número.

## 1.72.0 — 2027-01-02

- Karla pregunta, después de enviar un aviso de error, si el equipo puede escribir a la persona por Telegram. Solo si dice que sí añade su usuario en un comentario público, y se puede quitar con un botón (ADR 0084).
- A quien sigue un aviso, Karla le cuenta también las correcciones propuestas, no solo las respuestas y el cierre (ADR 0084).

## 1.71.1 — 2026-12-31

- El repositorio se abre ahora como un campus: el bot lo explica, llama «catálogo» a la lista y la enlaza con su dirección nueva (ADR 0067).

## 1.71.0 — 2026-12-30

- El anuncio de un recurso nuevo enlaza a su ficha en la calle del campus y en la lista del repositorio, en vez de al recurso directamente (ADR 0067).

## 1.70.1 — 2026-12-30

- Al añadir un recurso, el bot lee también lo que una página enseña dentro de un marco, en cualquier web y no solo en Google Sites (ADR 0004).

## 1.70.0 — 2026-12-30

- Todo lo de la guía de vibe coding se lo cuenta Vera a Juanjo por su chat privado, y a ella le pide deshacer un cambio o quitar una lección de los agentes (ADR 0083).

## 1.69.0 — 2026-12-30

- Karla, la ayuda para enseñar, las fichas y los temas sin resolver pasan a Claude Sonnet 5.6, después de comparar sus respuestas con las del 5.5 (ADR 0082).

## 1.68.0 — 2026-12-29

- Juanjo puede encargar a Vera, por privado, un cambio en la guía para que se haga en el momento, con el borrador que hayan visto (ADR 0081).
- Vera se acuerda entero del último texto que le ha enseñado a Juanjo, y los fallos de sus herramientas quedan en el registro.

## 1.67.0 — 2026-12-29

- Un recurso que sigue sin abrirse un mes después de avisar a su autor se retira solo; a Juanjo le llega después, con un botón para restaurarlo (ADR 0080).

## 1.66.0 — 2026-12-29

- Los recursos compartidos en Gemini que ya no existen cuentan como enlaces rotos, aunque Gemini responda como si estuvieran (ADR 0080).
- Si a una persona le fallan varios enlaces, recibe un solo mensaje con todos.
- El aviso sale ya a los autores, con el texto aprobado por Juanjo.

## 1.65.0 — 2026-12-29

- Los enlaces del repositorio de VCE que dejan de abrirse: a las siete noches seguidas, aviso a su autor y a Juanjo; un mes después, pregunta a Juanjo si se retiran, con botones (ADR 0080). El aviso a los autores espera a que Juanjo apruebe el texto.

## 1.64.0 — 2026-12-26

- Vera apunta lo que le falta a la guía cuando lo nota al contestar una duda, y lo tiene delante en la revisión del sábado (ADR 0070).

## 1.63.3 — 2026-12-26

- Redacción del aviso de cuenta robada: «hasta que recuperes tu cuenta siguiendo lo que se explica en…».

## 1.63.2 — 2026-12-26

- El aviso de cuenta robada dice que no se podrá escribir hasta recuperar la cuenta y avisar al administrador (ADR 0033).

## 1.63.1 — 2026-12-26

- El aviso de cuenta robada cita a la persona, para que le llegue, y cada una conserva el suyo (ADR 0033).

## 1.63.0 — 2026-12-26

- A un miembro con la cuenta robada ya no se le expulsa: se borra el mensaje y se queda en los cuatro grupos sin poder escribir hasta que Juanjo pulse «Deshacer» (ADR 0033).
- En el grupo queda un aviso con el enlace a cómo recuperar la cuenta.

## 1.62.0 — 2026-12-26

- El antispam quita el «¡Nuestro chat se muda!» de las cuentas robadas: un botón que abre una miniaplicación de un bot con el enlace escondido, lo mande quien lo mande (ADR 0033).

## 1.61.1 — 2026-12-26

- El aviso de Vera por privado explica que en el grupo basta con poner su nombre.

## 1.61.0 — 2026-12-26

- Vera conversa por privado con Juanjo y le contesta lo que le pide (ADR 0070).

## 1.60.0 — 2026-12-26

- Vera tiene una libreta de lecciones: Juanjo le corrige por privado y lo aplica desde la siguiente respuesta (ADR 0070).

## 1.59.0 — 2026-12-26

- Vera pone un emoticono sobre el mensaje de otra persona cuando basta con eso o viene a cuento (ADR 0070).

## 1.58.0 — 2026-12-26

- Cuando una sugerencia del grupo sale en la guía, Vera se lo cuenta a la persona que la hizo, con el enlace (ADR 0070).

## 1.57.0 — 2026-12-26

- Vera valora lo que le proponen para la guía: si le ve interés, lo apunta para la revisión del sábado; si no, dice por qué (ADR 0070).

## 1.56.0 — 2026-12-26

- Vera escribe como una persona, no como una máquina, y el día que no ha intervenido publica algo de interés general.
- Una conversación legítima con ella no tiene límite de respuestas; solo se acorta si el gasto se acerca a su tope (ADR 0070).

## 1.55.0 — 2026-12-26

- Vera entra en Vibe Coding Educativo y publica sin aprobación previa. Contesta también si la nombran sin arroba, y a lo que se pregunta a una persona concreta cuando esta no responde en doce horas (ADR 0070).
- El Bot de IA Educativa conoce a Vera, y ni él ni Karla contestan a los mensajes de otros bots.

## 1.54.0 — 2026-12-26

- Vera bot, la IA que cuida la guía «Vibe coding en marcha»: contesta en Vibe Coding Educativo si la mencionan o si una pregunta lleva cinco horas sin respuesta. De momento, cada respuesta espera el visto bueno de Juanjo (ADR 0070).
- El Bot de IA Educativa sabrá quién es Vera y remitirá a ella en cuanto esté en el grupo (`VERA=1`).

## 1.53.0 — 2026-12-25

- Al sacar de un grupo a una cuenta expulsada a mano de otro, los bots borran también lo que haya escrito allí en la última hora; antes solo la expulsaban y el mensaje se quedaba (ADR 0066).

## 1.52.0 — 2026-12-23

- Antispam: los bots quitan también a quien, siendo nuevo, manda un sticker de un paquete titulado en chino, japonés, coreano o cirílico, o tres veces el mismo sticker o archivo; y a quien nunca había escrito o llevaba más de 90 días callado y manda dos fotos seguidas sin texto, que sale también de los demás grupos (ADR 0033 y 0066).
- Una cuenta cuenta como nueva durante un día desde su primer mensaje; antes dejaba de serlo al cabo de una hora, más o menos.

## 1.51.0 — 2026-12-22

- La Biblioteca digital admite también libros EPUB: el bot los lee, hace su ficha y los publica como los PDF, y la Sala de lectura los abre en su lector. Los que llevan protección anticopia no se pueden leer y se dice (ADR 0069).

## 1.50.3 — 2026-12-19

- El mensaje a quien entra dice «Para pertenecer al grupo, pulsa…» y no «Para poder escribir en el grupo»: quien no supera la prueba sale del grupo, no se queda dentro sin escribir (ADR 0065).

## 1.50.2 — 2026-12-11

- El bot sabe de qué documento le hablan después de enseñar o publicar una ficha de la Biblioteca digital: lo que hace en la biblioteca por su cuenta (la ficha, la publicación, cancelar o quitar) le llega como nota con el siguiente mensaje, igual que en el repositorio (ADR 0052).

## 1.50.1 — 2026-12-11

- La web de la biblioteca se llama «Sala de lectura», para no confundirla con el tema Biblioteca digital: así lo dicen el enlace de la ficha y el aviso. El aviso dice «en menos de 20 minutos», lo medido, y no «unos 30» (ADR 0068).

## 1.50.0 — 2026-12-11

- El anuncio de «¡Comparte tu App!» lleva, debajo del enlace del recurso, su sitio en el campus de Vibe Coding Educativo. Si la web aún no lo tiene, un aviso debajo dice que estará en uno o dos minutos; el bot lo borra en cuanto ya está (ADR 0067).

## 1.49.1 — 2026-12-11

- Sin copia de la Biblioteca digital en Hugging Face: el bot ya no la pone al día y se ha borrado (ADR 0068).

## 1.49.0 — 2026-12-11

- La ficha que el bot publica en la Biblioteca digital lleva el enlace para leer el documento en la web de la biblioteca. Debajo, un aviso dice que estará disponible en unos 30 minutos; el bot lo borra en cuanto el documento ya está en la web (ADR 0068).

## 1.48.0 — 2026-12-11

- Lo que se publica en el tema Biblioteca digital sale en la web en unos minutos, sin esperar las 48 horas. Si quien lo aportó lo quita del grupo con el botón del bot, el bot lo retira también de la web, del almacén de PDF y de Hugging Face (ADR 0068).

## 1.47.0 — 2026-12-11

- El bot mantiene la web de la Biblioteca digital: lo que se publica en el tema lo prepara con su ficha (Claude Haiku) y, pasadas las 48 horas en que quien lo aporta puede quitarlo, sube el PDF al almacén si la licencia lo permite, añade la ficha a la web y pone al día la copia de Hugging Face. Si algo falla, el almacén se llena o el token va a caducar, avisa a Juanjo (ADR 0068).

## 1.46.0 — 2026-12-09

- El bot admite los recursos con el semáforo de privacidad en rojo, en las altas y en los cambios de enlace: se publican con su color en la ficha, para que quien la mire decida. El aviso nocturno a los autores ya no dice que el enlace se desactiva, porque la web abre las rojas como las demás. La ayuda lo explica en los cinco idiomas (ADR 0053).

## 1.45.0 — 2026-12-08

- El bot da sitio en el campus de Vibe Coding Educativo a cada recurso que da de alta: elige su aula y su pared, le pone el nombre corto del cuadro y el semáforo de privacidad le hace la captura. Cada noche se hacen las capturas que falten y se quita del campus lo que se haya dado de baja. Si algo falla, el recurso espera en el edificio de «Novedades» y se coloca con el alta siguiente. Mientras el campus no esté publicado, no hace nada (ADR 0067).

## 1.44.1 — 2026-12-07

- El bot encuentra la licencia de un recurso aunque el pie lo dibuje un programa al abrirse la página, GitHub no la identifique o la página sea muy larga: lee también los programas que carga la página, los archivos de licencia y el README de su repositorio. Cronografía se había rechazado por no tenerla.
- Si no encuentra ninguna pero no ha podido leer todo el recurso, dice que no ha podido comprobarla, no que no exista (ADR 0004).

## 1.44.0 — 2026-12-07

- La cuenta que una persona de la administración expulsa a mano de uno de los cuatro grupos no puede estar en los demás durante seis meses: sale si ya estaba dentro y, si entra, sale sin prueba. Juanjo recibe un aviso con «Deshacer», que la readmite en todos. La lista no lleva nombres y lo caducado se borra solo (ADR 0066).

## 1.43.2 — 2026-12-07

- Los bots verifican a quien entra y borran los avisos de entrada sin preguntar antes a Telegram si AntiUserbotsBot sigue en el grupo: ya no actúa en ninguno. Cuando Telegram contestaba a esa pregunta con un error, la gente entraba sin prueba y el aviso «se unió al grupo» de las cuentas expulsadas se quedaba (ADR 0065).

## 1.43.1 — 2026-12-06

- El amarillo por un servicio que solo se ve en el código lo dice con su duda: «Desde fuera no se puede saber si le manda datos personales: amarillo por precaución».
- Los Apps Script revisados a mano, cuyo código se ha leído y no recibe datos personales, no cuentan como envío de datos. El primero, el de Visor Web-ZIP y OpenWorksheets, que siguen en verde (ADR 0053).

## 1.43.0 — 2026-12-06

- El semáforo de privacidad mira también el código de la propia web, no solo lo que se ve por la red al abrirla: un servicio de datos que solo conecta al usarse (un ranking, una partida en línea, una hoja de Google) da amarillo, y un rastreador comercial que espera al aviso de cookies, rojo. En la pasada de prueba, 11 aplicaciones pasaban de verde a amarillo y ninguna a rojo (ADR 0053).

## 1.42.1 — 2026-12-06

- La verificación se pone en marcha en cada grupo donde AntiUserbotsBot ya no es administrador, aunque siga dentro: en EduMedia-IAG, Raül le quitó el cargo y lo dejó como miembro, y el bot seguía sin verificar (ADR 0065).

## 1.42.0 — 2026-12-04

- Al entrar alguien que no había escrito nunca en el grupo, el bot lee la descripción de su perfil: si está en chino, japonés, coreano o cirílico, o vende créditos de API, sale sin prueba y sin haber escrito, y el aviso a Juanjo cita esa descripción (ADR 0065).

## 1.41.4 — 2026-12-04

- El aviso «se unió al grupo» de quien pasa la prueba y después sale por el antispam también se borra (ADR 0065).

## 1.41.3 — 2026-12-04

- El aviso de Telegram «se unió al grupo» vuelve a verse cuando la persona pasa la prueba o ya había escrito en el grupo; solo se borra el de quien no la pasa o sale por el antispam (ADR 0065).
- Las pruebas de «llevar la pregunta al grupo» apagan «Avísame si lo aprendes», que en el contenedor está encendido y les añadía un botón.

## 1.41.2 — 2026-12-04

- Los bots borran el aviso de Telegram «se unió al grupo», como hacía AntiUserbotsBot (ADR 0065).

## 1.41.1 — 2026-12-04

- La verificación de quien entra se pone en marcha sola en cada grupo donde ya no está AntiUserbotsBot: en EduMedia-IAG, en cuanto Raül lo quite, sin tocar nada (ADR 0065).

## 1.41.0 — 2026-12-04

- Los bots verifican a quien entra por primera vez, en lugar de AntiUserbotsBot: le quitan el permiso de escribir y le piden que pulse, entre cuatro emoticonos, el que se le nombra. Si acierta puede escribir; si falla o no contesta en dos minutos, sale del grupo 35 segundos y puede volver a intentarlo. En ChatGPT-IA-edu, Vibe Coding Educativo y eXeLearning; en EduMedia-IAG sigue AntiUserbotsBot hasta que Raül lo quite (ADR 0065).
- La regla del nombre ya no echa dos veces a la misma cuenta.

## 1.40.0 — 2026-12-04

- El antispam quita a quien, sin haber escrito nunca en el grupo, manda tres veces el mismo texto, y borra las tres: las flechas repetidas y el mismo enlace una y otra vez, que antes se quitaban a mano (ADR 0033).

## 1.39.0 — 2026-12-04

- El antispam ya no tiene la regla de la ráfaga (más de 5 mensajes en un minuto de alguien nuevo): no actuó nunca, y las flechas que la motivaron llegaban a dos por minuto. Bajarla habría echado a gente legítima (ADR 0033).

## 1.38.0 — 2026-12-04

- Revisión semanal del spam, que hace el Mochuelo cuando lo convoca el cartero de Vilamussol: mira lo que los administradores han quitado a mano y el antispam no, propone reglas nuevas probadas con la historia de los grupos y la retirada de las que llevan más de 90 días sin actuar; nada se aplica sin el sí de Juanjo. Nuevos: `nas/spam.py`, `nas/NORMAS-spam.md` y `docs/spam-aprendido.md`. El antispam apunta qué regla actúa en `datos/antispam-reglas.jsonl`, sin datos de la persona (ADR 0064).
- En los textos de Karla, el botón «No me avises» tenía otra versión anterior («No hace falta») con el mismo nombre, que nunca se mostraba y dejaba en rojo la comprobación de GitHub desde el 01-12-2026: se quita. Karla no cambia.

## 1.37.0 — 2026-12-04

- El antispam quita también la reventa de créditos de API de IA en inglés: alguien que nunca había escrito en el grupo y pone dos precios o más en forma de multiplicador («GPT x0.03») o remite a su perfil («check my profile»). Se colaba porque las cuentas tienen nombre latino y no escriben en chino ni mencionan bots (ADR 0033).

## 1.36.0 — 2026-12-04

- El Repositorio de recursos de Vibe Coding Educativo ya no es una hoja de cálculo de Google: está en `datos/recursos.json` de app_edu, en GitHub, y el bot y el semáforo de privacidad lo escriben allí con un commit por cambio (`scripts/catalogo_datos.py`). Los correos de quienes usaron el antiguo formulario pasan al bot (`datos/correos_formulario.json`, en la copia diaria) y el Apps Script solo los manda. `semaforo.py pasada --sin-hoja` pasa a ser `--sin-escribir` (ADR 0063).

## 1.35.0 — 2026-12-02

- La revisión de las preguntas sin resolver la hace el Mochuelo, el agente del NAS, una vez por semana: investiga, prueba las recetas de eXeLearning en el NAS, las hace validar por otro agente y las publica para Karla; lo que cambia un bot o sale fuera se lo propone a Juanjo (ADR 0061). Nuevas: `nas/revision.py`, `nas/exe-exportar.py`, `nas/pruebas-exelearning.sh` y sus normas, `nas/NORMAS-revision.md`.
- «Avísame si lo aprendes» también en el Bot de IA Educativa, que vuelve a preguntar en todos los grupos y en la lengua de la persona (ADR 0059).

## 1.34.0 — 2026-12-02

- Al leer un mensaje que no responde a ningún otro, los dos bots ven también los tres anteriores del mismo tema de las seis horas previas, marcados como posible contexto: en Telegram se contesta a menudo seguido, sin «responder», y el bot llegó a citar «La api va de pago por uso» como si hablara de Claude cuando era de Google AI Studio (ADR 0060).

## 1.33.0 — 2026-11-29

- Revisión del repositorio de VCE: el 11-12 los GPT se retiran solos, sin esperar la confirmación de Juanjo, que recibe después lo retirado; OpenAI los retira ese mismo día. Los enlaces rotos y las licencias siguen esperando su confirmación (ADR 0039).

## 1.32.0 — 2026-11-29

- Cada pregunta sin resolver guarda cómo acabó la respuesta (por qué se paró Claude, cuántas búsquedas hizo y si la revisión de las citas cambió el texto), para saber por qué sale una respuesta vacía (ADR 0007).
- Karla solo marca una pregunta como no resuelta si no ha podido dar nada que sirva: dar una solución propia, explicar que algo no se puede, dar el dato o diagnosticar un archivo es responder (ADR 0007).

## 1.31.0 — 2026-11-29

- Karla busca en la documentación de eXeLearning por raíces y con más peso para el significado que para las palabras: con preguntas de docentes que cuentan el problema a su manera, el apartado que responde le llega en 41 de 59 casos, frente a 34 (ADR 0058).

## 1.30.0 — 2026-11-29

- Buscar a una persona con el nombre mal escrito: si nadie se llama así, los dos bots dan las de nombre parecido («Raul Tores» → Raül Torres), marcadas como aproximadas para que confirmen que es ella (ADR 0057).
- Las tablas de raíces se crean y consultan con funciones comunes (`buscador.crear_raices()` y `buscar_raices()`). La documentación, el repositorio y la hemeroteca siguen buscando como antes: medido, no compensa (ADR 0056).

## 1.29.0 — 2026-11-29

- La búsqueda por palabras de los dos bots compara raíces («aplicación» encuentra «aplicaciones»), deja fuera las palabras que no distinguen nada («quién», «para») y, si un nombre no sale, prueba con los parecidos («Vilella» encuentra «Vilela»). El índice se rehace solo en su próxima pasada (ADR 0056).

## 1.28.2 — 2026-11-29

- En el privado a quien sale en el diario, cada titular va en negrita, no entre comillas (ADR 0036).

## 1.28.1 — 2026-11-29

- En el aviso del diario, una línea en blanco entre la fecha y el saludo (ADR 0055).

## 1.28.0 — 2026-11-29

- El texto del aviso del diario sale como mensaje enriquecido: la primera línea resaltada y los puntos en una lista de verdad, no líneas con «•». Si Telegram lo rechaza, sale como antes (ADR 0055).

## 1.27.1 — 2026-11-29

- El archivo de los grupos (`exportar.py`) lee también los mensajes enriquecidos de Telegram (listas, encabezados, tablas), que traen el texto aparte y se guardaban vacíos. Su texto sale llano, con los puntos de una lista como «• …» (`rico.py`).

## 1.27.0 — 2026-11-27

- El aviso del diario sale en dos mensajes: primero la portada, sin sonido, y después el texto, que ocupa ya todo el ancho. En un solo mensaje, Telegram estrechaba el texto al ancho de la portada. Solo suena el segundo (ADR 0054).

## 1.26.1 — 2026-11-25

- El antispam quita también el mensaje de tanteo de una red de cuentas de spam: alguien que nunca había escrito en el grupo y manda solo «DD» o «dd». Esas cuentas, con nombres latinos sin sentido, se colaban porque la regla solo miraba el chino, el cirílico, los bots y las ráfagas (ADR 0033).

## 1.26.0 — 2026-11-21

- Los dos bots recuerdan qué hicieron en cada respuesta anterior: cuántas búsquedas hicieron y de qué. Antes, del historial solo veían el texto, y el Bot de IA Educativa llegó a corregirse en falso («no la había comprobado») y a decir que había buscado cuando no (ADR 0052).
- El Bot de IA Educativa sabe en la conversación lo que el programa ha mandado con botones: la ficha publicada, el anuncio para «¡Comparte tu App!», si se publicó, se quitó o se canceló (ADR 0052).
- Al quitar del grupo un anuncio de «¡Comparte tu App!», el bot ofrece «Rehacer el anuncio»: se pide el cambio con palabras (por ejemplo, en otro idioma), se enseña el mensaje nuevo y se publica con los botones de siempre. Vale durante 48 horas desde la publicación (ADR 0052).
- Las respuestas ya no muestran los nombres internos de las herramientas, no dicen que algo no está en un sitio donde no han buscado y no cuentan como no resueltas cuando dan lo que se pedía (ADR 0052).

## 1.25.1 — 2026-11-21

- Cuando la Biblioteca digital no acepta un documento, el bot deja claro que enviarlo a revisión lo decide quien lo manda: «Si crees que debería publicarse, puedes enviarlo para revisión», con el botón «Enviar para revisión» (ADR 0050).

## 1.25.0 — 2026-11-21

- Cuando la Biblioteca digital no acepta un documento por un motivo en que el bot puede equivocarse, quien lo manda puede pedir una revisión manual. Ocurre cuando cree que no trata de IA en educación, que está repetido o que su licencia no deja compartirlo, cuando no puede leer el texto y cuando el archivo pesa demasiado. A Juanjo le llegan quién lo manda, el documento, la ficha y el motivo, con botones para publicarlo con el archivo, solo la ficha o no publicarlo. La persona recibe la decisión, y lo que se publica tras un rechazo queda apuntado para corregir el filtro. Como mucho, tres peticiones por persona y día. Las respuestas ya no invitan a subir el documento directamente al tema, que está cerrado (ADR 0050).

## 1.24.0 — 2026-11-21

- La Biblioteca digital descarga los documentos que se le mandan con un enlace de Google Drive. Antes contestaba que no había ningún documento, porque la página de Drive solo muestra un visor (ADR 0049).

## 1.23.1 — 2026-11-21

- La Biblioteca digital adjunta el archivo de cualquier documento con una licencia Creative Commons nombrada con su abreviatura y su versión, también las NoComercial y SinDerivadas. Antes dejó sin archivo un documento CC BY-NC-ND 3.0 (ADR 0048).

## 1.23.0 — 2026-11-21

- La Biblioteca digital ya no da por repetido un documento nuevo si el título no lo confirma: el del candidato tiene que estar en su texto y coincidir con el del documento. Antes rechazó el «Manual urgente sobre IA en el aula» confundiéndolo con una guía de 2024 (ADR 0048).
- Si alguien manda a la Biblioteca un enlace de LinkedIn, X, Facebook, Instagram, Threads, TikTok o Bluesky, el bot le explica que es una publicación y le pide el PDF o el enlace oficial del documento (ADR 0048).

## 1.22.0 — 2026-11-21

- La Biblioteca digital reconoce la licencia general del Consejo de la UE, la Comisión Europea y el Parlamento Europeo. Un PDF descargado de sus webs oficiales se publica con el archivo, aunque el propio documento no indique licencia, y la ficha incluye la norma que lo permite. Si el documento reserva sus derechos de forma expresa, se publica solo la ficha (ADR 0046).

## 1.21.1 — 2026-11-18

- La Biblioteca digital registra cada publicación al enviarla y compara las direcciones y la huella del PDF antes de preparar su ficha y al confirmar su publicación. También comprueba las direcciones de las fichas del historial. Así puede devolver el enlace existente aunque Telegram aún no se haya indexado (ADR 0045).

## 1.21.0 — 2026-11-18

- Al recibir un enlace suelto, el bot distingue un documento de una aplicación cuando la página ofrece indicios claros. Si hay duda, pregunta a qué destino se quiere aportar o si solo se quiere consultar el enlace (ADR 0044).

## 1.20.2 — 2026-11-18

- La Biblioteca digital lee la licencia de la versión del artículo en arXiv. Si permite compartir ese PDF, el bot lo adjunta e incluye la licencia y su fuente en la ficha. También acepta enlaces directos a fichas y PDF de arXiv (ADR 0043).

## 1.20.1 — 2026-11-16

- La ayuda de Karla dice, en los cinco idiomas, que también se le puede mandar el `.zip` de un estilo con la duda (ADR 0042).

## 1.20.0 — 2026-11-16

- Karla lee el código de los estilos de eXeLearning: si le mandan un estilo en ZIP, o un `.elpx` con un estilo propio, ve su `config.xml`, `style.css` y `style.js` (sin comentarios, hasta 80.000 caracteres) y busca en ellos la causa del fallo. De un estilo oficial solo dice cuál es (ADR 0042).

## 1.19.0 — 2026-11-16

- El aviso de la semana del boletín semanal lo publica el Bot de IA Educativa, no la cuenta de Juanjo: el lunes a las 8:00, el mensaje y, en ChatGPT-IA-edu y Vibe Coding Educativo, el vídeo y el pódcast en el tema «Resumen semanal». Si algo falla, lo reintenta durante ocho horas y, si no sale, avisa a Juanjo (ADR 0041).

## 1.18.0 — 2026-11-15

- El Bot de IA Educativa manda a Juanjo por privado el informe del día del Diario de IA Educativa en cuanto el diario lo deja: qué se ha publicado, si se usó la reserva, a quién se escribió y qué ha fallado (ADR 0040).

## 1.17.0 — 2026-11-14

- Al acabar el plazo de los avisos de la revisión del repositorio (el 29-11-2026 los enlaces que no se abren y las licencias incompatibles; el 11-12-2026 los GPT), a las 9:00, el bot vuelve a comprobar lo pendiente con la misma comprobación que «Ya lo he corregido», da por corregido lo que ya cumple y manda a Juanjo la lista de lo que sigue sin cumplir, con una casilla por recurso, «Retirar los marcados» y «No retirar ninguno». Solo se retira lo que él confirma, guardando antes la ficha entera para poder devolverla (`avisos.py restaurar`); al retirar lo del 29-11, se desfija el aviso del grupo. Un enlace que vuelve a abrirse sin licencia no se retira: queda como recomendación (ADR 0039).

## 1.16.2 — 2026-11-14

- Cuando el Bot de IA Educativa recomienda una herramienta o un servicio (un Gem, un GPT, NotebookLM, una app), busca antes en los grupos y en el diario si se ha dicho que cambia de nombre o desaparece, y lo avisa junto a la recomendación. Y no ofrece hacer nada que no pueda, como preguntar a otra persona (ADR 0038).
- Las preguntas sin resolver por un error guardan el tipo de error, en los dos bots, para saber al revisarlas por qué fallaron (ADR 0007).

## 1.16.1 — 2026-11-14

- Las preguntas sin resolver de los dos bots guardan también lo que respondió el bot (los primeros 1.500 caracteres) y si se quedó sin terminar la búsqueda, para saber al revisarlas si contestó a medias o nada. Siguen sin nada de quien pregunta (ADR 0007).

## 1.16.0 — 2026-11-14

- El aviso diario del Diario de IA Educativa lleva como imagen grande la portada del número, de la cabecera a la viñeta, la misma en los tres grupos. Si aún no está en la web a las 7:00, el bot espera hasta 20 minutos y después sale con la imagen de antes (ADR 0037).

## 1.15.1 — 2026-11-13

- El mensaje privado del diario empieza saludando por el nombre: «Buenos días, Nombre. Hoy el Diario de IA Educativa cuenta lo que has compartido:» (ADR 0036).

## 1.15.0 — 2026-11-13

- Quien ha aportado algo que sale en el Diario de IA Educativa (un documento de la Biblioteca digital, un recurso del repositorio o el recurso que cuenta una pieza) recibe un mensaje privado del bot con el titular y el enlace de cada pieza, y un botón para no recibirlos más (ADR 0036).

## 1.14.2 — 2026-11-12

- Los documentos con licencias abiertas de gobiernos (Open Government Licence del Reino Unido, Licence Ouverte de Francia) o de documentación y datos (GFDL, The Unlicense, Open Data Commons) se publican en la Biblioteca digital con su archivo. Antes salía solo la ficha, como si la licencia no dejara compartirlo (ADR 0019).

## 1.14.1 — 2026-11-12

- El enlace que se manda después de `/biblioteca` va a la Biblioteca digital aunque no acabe en `.pdf`. Antes, el de una página que presenta el documento se tomaba como un recurso para el repositorio de Vibe Coding Educativo y se pedía su licencia de código (ADR 0035).

## 1.14.0 — 2026-11-12

- Para añadir un documento a la Biblioteca digital basta con mandar su enlace: el del PDF o el de la página que lo presenta. El bot busca el documento en la página, lo descarga y sigue como con un PDF enviado; si su web no deja descargarlo a un programa, como el repositorio de la UNESCO, da el enlace directo del documento para descargarlo y mandárselo. Una página sin documento no se añade (ADR 0035).

## 1.13.0 — 2026-11-11

- Quien escribe los cambios de la ficha de su recurso como un mensaje más, sin pulsar «Cambiar», ya no recibe una búsqueda sin resultado: el bot los aplica a la ficha que tiene a la vista o al recurso publicado que nombra; si tiene varios, pregunta cuál con un botón por recurso, el último primero, y enseña la ficha cambiada antes de guardar nada (ADR 0004).
- Una pregunta que es solo un nombre o un título («Selfie for teachers») se responde en el idioma de la conversación y no cambia el idioma del bot (ADR 0005).
- Si no encuentra nada, el bot ya no propone buscar con otras palabras lo que ya ha buscado él; como mucho, ofrece buscar en un solo grupo o en unas fechas.

## 1.12.0 — 2026-11-10

- Si el bot no consigue leer un recurso (no ve qué hace o el enlace no se abre), ofrece «Pedir una revisión»: le llega a Juanjo con lo que ha pasado y un botón «Volver a leer», que lo lee otra vez y sigue el alta con su autor (ADR 0004).

## 1.11.3 — 2026-11-10

- El bot lee las aplicaciones publicadas en Google Sites: saca el código de cada bloque «Insertar código» de la página, con su licencia, y lee la web de cada bloque «Insertar URL». Antes solo le llegaba el código de carga de Google, que ocupa los primeros 95 000 caracteres de la página, y pedía el código aparte (ADR 0004).

## 1.11.2 — 2026-11-07

- El bot cuenta cada día, y no cada semana, cuántas personas hay en cada grupo para el Diario de IA Educativa; si pasan dos días sin cifras, avisa (ADR 0032).

## 1.11.1 — 2026-11-07

- El aviso de cada comentario del diario lleva el comentario entero, y el bot lo sabe (ADR 0034).

## 1.11.0 — 2026-11-07

- En privado, el bot lee el mensaje al que se responde citándolo, con sus enlaces, y responde sobre él: también sobre los avisos que otros programas mandan en su nombre (ADR 0034).
- El bot sabe de los comentarios del Diario de IA Educativa: cómo se comenta, se responde o se borra un comentario, y que avisa de cada comentario nuevo a Juanjo de Haro y a Raül Torres (ADR 0034).

## 1.10.0 — 2026-11-07

- Antispam en los grupos, sin IA: el Bot de IA Educativa y Karla bot borran y expulsan a quien, sin haber escrito nunca en el grupo, escribe en chino, japonés, coreano o cirílico, menciona varios bots o manda una ráfaga de mensajes, y a quien entra con el nombre en esas escrituras. Cada expulsión llega a Juanjo por privado con un botón «Deshacer» (ADR 0033).

## 1.9.1 — 2026-11-07

- Cada grupo recibe el aviso del Diario de IA Educativa con su propia imagen de vista previa: si el aviso trae el enlace de la página de entrada de su grupo, el bot lo usa en lugar del general (ADR 0029).

## 1.9.0 — 2026-11-05

- El Bot de IA Educativa explica el MIAE y la guía Vibe coding responsable con sus textos completos, al día y en los cinco idiomas: en qué nivel del MIAE está un uso de la IA (y qué le falta saber para decirlo), cómo declararlo, qué pide cada recomendación de la guía, qué licencia poner o cómo evaluar con la VCER, con el enlace de la página de cada apartado. En la ayuda para enseñar también los usa, revisados y citados como el resto de fuentes (ADR 0031).

## 1.8.1 — 2026-11-05

- Las piezas del diario que no salen de un mensaje de los grupos (las del repositorio) se citan con la pieza y sus fuentes, sin decir que les falta el mensaje (ADR 0030).

## 1.8.0 — 2026-11-05

- El bot busca en lo publicado por el Diario de IA Educativa, al día cada mañana en cuanto sale el número: dice qué trae un número o el de un día y si el diario ha contado algo, citando primero el mensaje original del grupo y debajo la pieza del diario (ADR 0030).
- Quien no encuentra los números anteriores del diario recibe el enlace de la hemeroteca, en castellano y en catalán.

## 1.7.1 — 2026-11-04

- La descripción de las imágenes de los grupos se limita a la imagen: ya no juzga el mensaje ni sus enlaces. Había dado por «una entrada antigua de otro sitio» un blog con fecha de 2013 en la dirección que se había vuelto a publicar ese día con una aplicación nueva, y el Diario de IA Educativa la descartó por eso (ADR 0028).

## 1.7.0 — 2026-11-04

- El aviso diario del Diario de IA Educativa llega con formato: el número en negrita, la fecha, un saludo y dos o tres puntos, y encima la imagen del número en grande (ADR 0029).

## 1.6.0 — 2026-11-03

- El bot describe con Claude Haiku las imágenes que se comparten en los grupos, con el texto que se lee en ellas, y las usa al buscar y al ayudar a preparar clases; el Diario de IA Educativa también las lee (ADR 0028).

## 1.5.2 — 2026-11-03

- Cuando el bot no admite un recurso por no tener licencia abierta, explica que la licencia tiene que ponerla su autor en el propio recurso y qué pedir a la IA con la que lo hizo: la línea SPDX al principio del código y la licencia visible en el pie (ADR 0004).

## 1.5.1 — 2026-11-03

- Si se cambia el autor de una ficha y la persona tiene más recursos con otro nombre, al publicar el bot pregunta si lo cambia en todos o solo en ese, para los recursos firmados a varias manos (ADR 0027).

## 1.5.0 — 2026-11-03

- Al dar de alta un recurso del repositorio de Vibe Coding Educativo, si el nombre de Telegram tiene menos de tres letras («D»), el bot pide una vez el nombre con el que se quiere firmar y lo recuerda para los siguientes.
- Si se cambia el autor de una ficha, el nombre nuevo se guarda y se cambia en todos los recursos de esa persona; la ficha lo avisa antes de publicar (ADR 0027).

## 1.4.5 — 2026-11-03

- Los PDF nuevos de la Biblioteca digital guardan también su texto entero, para los artículos del Diario de IA Educativa (ADR 0026).

## 1.4.4 — 2026-11-03

Las fichas de la Biblioteca digital llevan la dirección del documento. Si el documento no la trae, el Bot de IA Educativa la busca en internet (la página oficial de su autor o su editorial) y, si no la encuentra, la pide a quien lo envía, con un botón «Sin enlace» para quien no la tenga. La ficha ya no termina con «Para crear un resumen como este, utiliza…», sino con «(Para publicar un documento en la Biblioteca digital, envíaselo por privado a @IAEducativa_bot)» (ADR 0002).

## 1.4.3 — 2026-11-02

A quien pregunta cómo recibir el Diario de IA Educativa, el Bot de IA Educativa le dice que no hay boletín por correo, que el número del día se publica cada mañana en los tres grupos y que fuera de ellos se puede seguir por RSS, en castellano o en catalán. Ya no remite a nadie las dudas sobre el diario.

## 1.4.2 — 2026-11-02

El Bot de IA Educativa sabe que publica el aviso del Diario de IA Educativa: a «¿publicas tú el diario?» o «¿qué es el diario?» responde que cada mañana a las 7:00 publica el aviso en los tres grupos, qué recoge el diario y su web, en castellano y en catalán; como no lo lee, para lo que trae un número remite a la web (ADR 0025).

## 1.4.1 — 2026-11-02

Responder en el grupo a un mensaje que el bot publica por su cuenta (el aviso del diario, el resumen de los viernes) ya no recibe «escríbeme por privado», aunque lleve una pregunta: el bot calla. La mención y los comandos siguen remitiendo al privado (ADR 0020).

## 1.4.0 — 2026-11-01

Cada mañana a las 7:00, el aviso de «Tiza y Algoritmo», el diario de los grupos, en el tema General de ChatGPT-IA-edu, Vibe Coding Educativo y EduMedia-IAG. El texto llega redactado y repasado del diario; el bot solo lo publica, una vez por grupo y día (ADR 0025).

## 1.3.3 — 2026-11-01

Cuando un bot llega a su tope del mes, dice solo que ahora no puede responder y que volverá a funcionar el día 1, sin hablar de presupuesto: los problemas de dinero se le avisan a Juanjo, no a quien pregunta (ADR 0024).

## 1.3.2 — 2026-11-01

Si Anthropic deja de atender a un bot porque se han acabado los créditos o se ha llegado a un límite de gasto de la Console, el bot avisa a Juanjo una vez, con la causa, hasta que vuelva a funcionar (ADR 0024). A quien pregunta no se le dice nada de dinero.

## 1.3.1 — 2026-11-01

El mensaje que lleva una pregunta al grupo dice ahora que se contesta allí, respondiendo a ese mensaje, y a quién se le hará llegar por privado: la frase anterior se podía leer como si hubiera que escribir al bot.

## 1.3.0 — 2026-11-01

Dos ideas del análisis competitivo del 01-11 (ADR 0023). **Preguntar en el grupo**: cuando un bot no encuentra la respuesta, o la persona pulsa 👎, ofrece llevar la pregunta al grupo con su nombre; antes enseña el mensaje tal como quedará, y quien responda allí a ese mensaje le llega por privado durante una semana; se puede quitar en 48 horas, con un tope de tres al día por persona (no en EduMedia-IAG). **`/sinresolver`**, para Juanjo: las preguntas sin resolver agrupadas por temas con Sonnet, con qué las resolvería y un ejemplo literal de cada tema (unos 0,01 USD; sin gasto con menos de 5).

## 1.2.0 — 2026-11-01

Notas de voz en los dos bots (ADR 0022): un servicio de voz con faster-whisper «small», reutilizando la imagen, el entorno y el modelo ya descargado del boletín semanal; el bot enseña lo que ha entendido y responde como a una pregunta escrita. Sin gasto de API.

## 1.1.0 — 2026-11-01

Las mejoras del informe del 01-11 (ADR 0021): los mensajes reenviados llevan quién los escribió y cuándo, para que el bot dé con el hilo exacto; Karla ofrece avisar de cada respuesta del equipo a quien envía un aviso de error, y del cierre; Karla lee archivos `.elpx`, `.elp` y `.zip` (resumen del proyecto: versión, páginas, iDevices) y diagnostica con ellos; el bucle del índice avisa si la documentación de eXeLearning lleva tres días sin cambiar; y pedir aplicaciones o recursos de un tema va por la búsqueda normal, no por la ayuda para enseñar (de 0,08 a 0,003 USD).

## 1.0.0 — 2026-11-01

Primera versión etiquetada: los dos bots tal como corren en el NAS desde el 27-10-2026, con las correcciones de la revisión de seguridad del 31-10 (ADR 0019) y las del informe del 01-11 (ADR 0020): respuesta fija cuando Claude no deja texto, firma en los botones que borran lo publicado, reintento ante un 429 de Telegram, repuesto HTML con encabezados, tablas y citas, preguntas largas hasta 6.000 caracteres con aviso de recorte, enlaces de Telegram tratados como pregunta, sin aviso a quien responde al resumen semanal sin preguntar, enlace al código y versión en la ayuda, copia diaria con lo de Karla, pruebas en GitHub Actions y la cuenta de Juanjo fuera del código.
