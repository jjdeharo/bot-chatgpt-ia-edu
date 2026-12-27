# 70. Vera cuida la guía y ninguna pregunta de VCE queda sin respuesta

Fecha: 2026-12-26 · Estado: aceptado

## Contexto

La guía «Vibe coding en marcha» la mantiene un agente experto (ADR 8 de `guia-vibe`). Juanjo pidió que tuviera nombre, perfil e imagen
y que participara en el grupo Vibe Coding Educativo, sin ser «un listillo que responde él solo a todo». El Bot de IA Educativa no sirve
para eso: funciona por privado y solo cuenta lo que se ha dicho en los grupos.

## Decisión de Juanjo

- **Bot propio**, Vera (@VeraVCEbot), solo en Vibe Coding Educativo y solo en el grupo. Por privado da un texto fijo, sin IA.
- **Ninguna pregunta se queda sin respuesta**: si en cinco horas nadie ha contestado, contesta ella. Si no hay respuesta, lo dice y la
  encamina, o la busca en internet. Lo que se pregunta a una persona concreta espera doce horas.
- **Si la nombran o le preguntan, entra en la conversación como una más**. Una conversación legítima no tiene límite de
  respuestas, salvo que el gasto se acerque a su tope; eso ella no lo dice.
- **Publica sin aprobación previa**: Juanjo lo va mirando en el grupo.
- **Habla como una persona, no como una máquina, y escribe al menos una vez al día**: si no ha tenido que intervenir, publica algo de
  interés general, de la guía o de otro tipo.
- **Un emoticono sobre el mensaje de otra persona**, cuando basta con eso, como hace cualquiera. A quien le habla: conformidad, un saludo o
  una broma amable. A los demás, si viene a cuento: una aplicación con trabajo detrás, una buena respuesta, un logro; nunca en debates,
  quejas o temas delicados. Juanjo: «cuando haga falta», sin cupo. Lo mira cada hora con Sonnet y deja de hacerlo si el gasto va justo.
  Con los mensajes de nueve días habría puesto 20 entre 120.
- **Por privado solo habla con Juanjo** («debe responderme lo que le pido»): le contesta a todo, también cómo es, qué ha hecho y cuánto gasta,
  sin los límites del grupo. A los demás, el texto fijo. Desde ahí no puede escribir en el grupo.
- **Libreta de lecciones** (`datos/lecciones-vera.json`). Juanjo le corrige por privado, con sus palabras; ella lo escribe como una norma
  general, le enseña cómo queda y la lee antes de cada respuesta, filtro y emoticono. Una nueva sustituye a la que contradice. Se ven con
  `/lecciones` y se quitan pidiéndolo; tiene un tope de palabras (ADR 0071). Solo valen las de su cuenta: lo que digan en el grupo no la cambia. Es suya y aparte: no lee la
  memoria de Juanjo, que tiene cosas privadas. Si lo que pide es un cambio en la guía, va a las sugerencias del sábado.
- **Si le proponen un cambio en la guía, lo valora ella** y decide según el interés que tenga (Juanjo). En el grupo mira qué dice ya
  la guía y contesta: si lo ve útil, lo apunta en `datos/sugerencias/guia.json`, sin quién lo dijo; si no, dice por qué. La decisión
  final es la del sábado, con la guía entera delante (ADR 9 de `guia-vibe`), y por eso no promete que saldrá. Cuando sale, se lo
  cuenta a la persona que la propuso, contestando a su mensaje con el enlace.
- **Lo que nota al contestar una duda también cuenta para la guía.** Juanjo la puso en el grupo «para que tenga experiencia directa con los
  usuarios», y eso se perdía. Si al contestar ve que la guía no lo dice, no se entiende, no coincide con lo que pasa o cuesta de encontrar, lo
  apunta en `datos/sugerencias/dificultades.json`, sin quién ni enlaces, y no lo dice en el grupo. El sábado lo tiene delante (ADR 11 de
  `guia-vibe`). Va aparte de las propuestas porque nadie ha pedido nada y no hay que contárselo a nadie cuando se arregla.
- **Pregunta al grupo lo que no sabe** (Juanjo, 26-12-2026; ADR 12 de `guia-vibe`). Las dudas las deja la revisión del sábado, con lo que
  cambiaría en la guía. Cuándo pregunta y lo que investiga por su cuenta, en el ADR 0071; nunca lo que el grupo ya ha contado.
  Cada mañana, durante siete días, recoge lo que contestan, sin nombres, en `datos/sugerencias/experiencias.json`. A quien le contesta en
  pocas palabras le pone un emoticono o le pide el dato que falte; a quien se explica, le responde (ADR 0076). Eso nunca cuenta como hablar por hablar.
- **Lo que hace el Bot de IA Educativa no lo hace ella** (quién dijo algo, cuándo, qué se ha dicho de un tema): lo sugiere. Lo que está
  en la guía, lo enlaza; lo que ya se contestó bien en el grupo, también.
- **Salvaguardas** contra quien la haga hablar por hablar o la use de IA gratuita.
- **Miembro normal**, sin permisos de administración, con una etiqueta que diga lo que hace.
- **La clave de API del Bot de IA Educativa**, sin una nueva.

## Cómo se ha hecho

- `scripts/vera.py` es un programa aparte: `bot.py` está hecho para conversar por privado. Comparte el buscador, la vigilancia del
  saldo y el índice del grupo, que se pone al día cada 15 minutos.
- **Filtro antes de Opus.** Primero, lo que no gasta: los topes de gasto y quién está en silencio ese día. Después Sonnet 5.6 clasifica el mensaje; con Haiku 5.5 contestaba de paso lo que debía
  rechazar. Basta con que aparezca su nombre, con arroba o sin ella; el filtro aparta a otras Veras y «de veras». A un saludo contesta
  con una frase, tres al día, y a los demás con un corazón. Cuando el gasto va
  justo (2 $ en el día o 21 en el mes), contesta tres veces a cada persona por conversación y seis al día, y la última la cierra. Solo una duda llega a Opus 5.6; a un encargo, a la charla o a otro tema se
  contesta con una frase, y si la persona insiste no se le contesta más ese día y Juanjo recibe un aviso.
- **Las preguntas sin respuesta** se miran cada 20 minutos, de 8 a 22 h, y las horas de noche no cuentan. Las busca Haiku en los tres
  últimos días, lleven o no signo de interrogación. No tienen cupo, solo el tope de gasto. Si una no le sale en tres intentos, avisa a
  Juanjo. Lo que se pregunta a una persona concreta, o a quien organiza el grupo, espera doce horas, y no habla en su nombre.
- **El mensaje propio** sale entre las 11 y las 19 h, a una hora distinta cada día, y solo si ese día no ha escrito. Si tiene una duda
  para el grupo, la pregunta; si no, el tipo rota: una novedad, un recurso de fuera o una idea de la guía. Lleva a la vista lo último del grupo y sus mensajes
  anteriores, para no repetirse. Si en tres intentos no le sale nada publicable, ese día no escribe.
- **Comprobación sin IA de lo que se publica** (`comprobar`): largo, sin bloques de código, sin mencionar a nadie más que a los otros
  dos bots y solo con enlaces que haya leído en esa consulta.
- **No ve quién escribió cada mensaje** del grupo: no lo necesita.
- **Gasto**: 25 $ al mes y 3 $ al día, en `datos/estado-vera.json`. Desde 18 $ al mes pasa a Sonnet 5.6.
- **El Bot de IA Educativa la conoce** con `VERA=1` en `nas/compose.yml`. Y no contesta a los mensajes de otros bots:
  Vera remite a él y, si no, respondería con su aviso de que solo atiende por privado.

## Riesgos

- Los mensajes del grupo pueden intentar darle órdenes. Sus herramientas solo leen, y lo que publica pasa por `comprobar`. La búsqueda y
  la lectura de páginas son las de la API: solo abren direcciones que ya han salido en la conversación.
- La clave es común: si el Bot de IA Educativa agota el tope de su espacio de trabajo, Vera se para, y al revés.
- Opus 5.6 exige que Anthropic conserve los datos 30 días, que es la conservación corriente de la API.

## Validación

- `pruebas/test_vera.py`, sin red: límites, silencios, gasto, cuándo la nombran, lo que no puede publicarse y las preguntas sin respuesta.
- Simulación con las cuatro últimas semanas del grupo (550 mensajes), como si mirara cada día a las 13 y a las 20 h: 8 mensajes
  señalados, 6 preguntas y 2 aplicaciones que alguien enseñaba.
- De esos 8 se probaron 7 con Opus: contestó a las 5 preguntas sin respuesta y calló ante las 2 aplicaciones. Entre 0,03 y 0,20 $
  cada una. Falta comprobarlo con el grupo de verdad.
