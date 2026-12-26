# 70. Vera cuida la guía y ninguna pregunta de VCE queda sin respuesta

Fecha: 2026-12-26 · Estado: aceptado

## Contexto

La guía «Vibe coding en marcha» la mantiene un agente experto (ADR 8 de `guia-vibe`). Juanjo pidió que tuviera nombre, perfil e imagen
y que participara en el grupo Vibe Coding Educativo, sin ser «un listillo que responde él solo a todo». El Bot de IA Educativa no sirve
para eso: funciona por privado y solo cuenta lo que se ha dicho en los grupos.

## Decisión de Juanjo

- **Bot propio**, Vera bot (@VeraVCEbot), solo en Vibe Coding Educativo y solo en el grupo. Por privado da un texto fijo, sin IA.
- **Ninguna pregunta se queda sin respuesta**: si en cinco horas nadie ha contestado, contesta ella. Si no hay respuesta, lo dice y la
  encamina, o la busca en internet.
- **Si la mencionan o le responden, contesta**, con un límite de respuestas por conversación.
- **Lo que hace el Bot de IA Educativa no lo hace ella** (quién dijo algo, cuándo, qué se ha dicho de un tema): lo sugiere. Lo que está
  en la guía, lo enlaza; lo que ya se contestó bien en el grupo, también.
- **Salvaguardas** contra quien la haga hablar por hablar o la use de IA gratuita.
- **Miembro normal**, sin permisos de administración, con una etiqueta que diga lo que hace.
- **La clave de API del Bot de IA Educativa**, sin una nueva.

## Cómo se ha hecho

- `scripts/vera.py` es un programa aparte: `bot.py` está hecho para conversar por privado. Comparte el buscador, la vigilancia del
  saldo y el índice del grupo, que se pone al día cada 15 minutos.
- **Filtro antes de Opus.** Primero los límites, que no gastan: 3 respuestas por conversación, 6 por persona y 10 en total al día a
  quien le habla. Después Haiku 5.5 clasifica el mensaje. Solo una duda llega a Opus 5.6; a un encargo, a la charla o a otro tema se
  contesta con una frase, y si la persona insiste no se le contesta más ese día y Juanjo recibe un aviso.
- **Las preguntas sin respuesta** se miran cada 20 minutos, de 8 a 22 h, y las horas de noche no cuentan. Las busca Haiku en los tres
  últimos días, lleven o no signo de interrogación. No tienen cupo, solo el tope de gasto. Si una no le sale en tres intentos, avisa a
  Juanjo. Quedan fuera lo que se pregunta a una persona concreta y lo que solo puede contestar quien organiza el grupo.
- **Comprobación sin IA de lo que se publica** (`comprobar`): largo, sin bloques de código, sin mencionar a nadie más que a los otros
  dos bots y solo con enlaces que haya leído en esa consulta.
- **No ve quién escribió cada mensaje** del grupo: no lo necesita.
- **Gasto**: 25 $ al mes y 2 $ al día, en `datos/estado-vera.json`. Desde 18 $ al mes pasa a Sonnet 5.6.
- **Aprobación**: con `APROBAR=1`, cada respuesta le llega a Juanjo con dos botones. Al publicar una pregunta sin respuesta se vuelve a
  mirar si alguien ha contestado mientras tanto.
- **El Bot de IA Educativa la conoce** con `VERA=1` en `nas/compose.yml`, que se pone cuando ella ya esté en el grupo.

## Riesgos

- Los mensajes del grupo pueden intentar darle órdenes. Sus herramientas solo leen, y lo que publica pasa por `comprobar`. La búsqueda y
  la lectura de páginas son las de la API: solo abren direcciones que ya han salido en la conversación.
- La clave es común: si el Bot de IA Educativa agota el tope de su espacio de trabajo, Vera se para, y al revés.
- Opus 5.6 exige que Anthropic conserve los datos 30 días, que es la conservación corriente de la API.

## Validación

- `pruebas/test_vera.py`, sin red: límites, silencios, gasto, aprobación, lo que no puede publicarse y las preguntas sin respuesta.
- Simulación con las cuatro últimas semanas del grupo (550 mensajes), como si mirara cada día a las 13 y a las 20 h: 8 mensajes
  señalados, 6 preguntas y 2 aplicaciones que alguien enseñaba.
- De esos 8 se probaron 7 con Opus: contestó a las 5 preguntas sin respuesta y calló ante las 2 aplicaciones. Entre 0,03 y 0,20 $
  cada una. Falta comprobarlo con el grupo de verdad.
