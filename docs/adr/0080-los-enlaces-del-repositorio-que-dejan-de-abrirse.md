# 80. Los enlaces del repositorio que dejan de abrirse

Fecha: 2026-12-29 · Estado: aceptado

## Contexto

Juanjo preguntó el 29-12-2026 qué pasa si un enlace del repositorio de VCE deja de funcionar. Hasta ese día, nada: la
pasada de cada noche del semáforo (ADR 0053) dejaba la ficha «sin evaluar» si la página no existía, o con el color que
tenía si el servidor no respondía, y nadie se enteraba. La revisión de enlaces rotos (ADR 0013 y 0039) se hizo una
vez, en octubre y noviembre.

Ese día, de 395 fichas, una daba 404 («Elige tu IA», explikarlos.github.io/elige-ia/). Otras dos salían como «no se
abre (error 403)» sin ser verdad: WordPress.com rechaza el navegador de la pasada, pero la página se abre.

El agente propuso avisar al autor y a Juanjo a las siete noches, preguntar a Juanjo por la retirada un mes después y
contarle solo a él los rechazos del servidor. Juanjo dijo que sí, y después cambió la pregunta por la retirada directa.

## Decisión

- `scripts/enlaces.py`, con la pasada que ya existe: no se abre nada de más. Lo que falla en el navegador se vuelve a
  pedir de forma sencilla, sin navegador; si así se abre, no cuenta. Quedan fuera las falsas alarmas de WordPress y las
  páginas que tardan demasiado en el navegador.
- Dos clases: **roto** (404, 410, error 5xx o sin respuesta) y **rechazo** (los demás 4xx).
- **A las 7 noches seguidas**, un aviso a su autor (por Telegram si el recurso está ligado a su cuenta; si no, por el
  correo del antiguo formulario) y otro a Juanjo, que dice por qué vía ha salido. Un rechazo, solo a Juanjo.
- **30 días después del aviso**, si no ha dejado de fallar ninguna noche, el bot lo retira solo y se lo dice después a
  Juanjo, con un botón «Restaurar» por recurso (1.67.0). El 29-12-2026 se había previsto preguntarle antes; ese mismo
  día lo cambió: «No me preguntes. Primero lo retiras y luego me informas con la opcion de restaurarlo». Los rechazos no
  se retiran.
- Al retirar, la ficha se guarda antes entera en `datos/retirados.json` (`plazos.quitar`, la misma función que el final
  de los plazos). Solo se retira lo visto caído esa noche o la anterior, y se vuelve a mirar justo antes. Lo hace el
  bot, que es quien escribe los dueños y los retirados. Si Telegram falla, el mensaje sale en la vuelta siguiente.
- Lo restaurado no se vuelve a avisar ni a retirar mientras siga con el mismo fallo; si se abre y cae más adelante, sí.
- Una noche en que el enlace se abre pone la cuenta a cero.
- Si una noche falla más del 10 % del repositorio, no cuenta: el problema está en el NAS o en su conexión.
- Los mensajes salen a las 9:00, no a las 3:30, y antes de cada uno se vuelve a mirar el enlace.
- `AVISOS_ENLACES`, en `nas/compose.yml`, vale lo mismo que `AVISOS_SEMAFORO`: `autores`, `juanjo` o vacío. En
  `autores` desde el 29-12-2026, con el texto aprobado por Juanjo ese día.
- **Una persona, un mensaje** (1.66.0): si a la vez le toca a varios recursos suyos, van en una sola lista. Lo
  retirado también le llega a Juanjo en una lista, con un botón por recurso.
- **Lo compartido en Gemini** (1.66.0) se mira aparte, con el navegador (`semaforo_auditar.gemini_caidos`). Gemini
  responde 200 con la misma página a cualquier dirección, también a una inventada; si lo compartido no existe, su
  programa cambia a la portada a los 5-10 s, y si existe enseña «Denunciar contenido». Para darlo por caído hay que ver
  la portada dos veces. Sin ninguna señal, tras cuatro visitas, esa noche ni suma ni pone la cuenta a cero. Cada noche
  se prueba también una dirección inventada: si parece viva, o si hay caídos y ninguno vivo, Gemini ha cambiado y nada
  cuenta.
- La cuenta la escribe solo el contenedor del semáforo, en `datos/semaforo/enlaces.json`; el bot la lee al pulsar un
  botón. Así dos contenedores no escriben el mismo archivo.

Lo de Gemini salió ese mismo día: Juanjo preguntó por «Laboratorio de tubos sonoros», que llevaba a la portada de
Gemini, y al mirar los 20 enlaces de Gemini del repositorio había 9 iguales.

## Alternativas descartadas

- Para Gemini, la dirección final que ya apunta la pasada: espera 3,5 s y solo vio 5 de los 9.
- Para Gemini, el título de la página: muchas aplicaciones vivas tardan más de 40 s en ponerlo, o no lo ponen.
- Avisar la primera noche: un servidor caído unas horas daría avisos inútiles.
- Preguntar a Juanjo antes de retirar, como en los plazos de noviembre (ADR 0039): lo descartó él.
- Usar `avisos.json` y sus plazos (ADR 0013): van por fechas fijas y con «Ya lo he corregido»; aquí la corrección se
  nota sola a la noche siguiente.

## Riesgos y limitaciones

- Al restaurar, la ficha vuelve con la fecha de ese día, como en el ADR 0039: sale entre las más nuevas.
- Una página que responde bien pero ya no es la aplicación (un dominio caducado con publicidad, un «no encontrado» con
  código 200) no se detecta.
- La señal de Gemini depende de su página y de su texto en español. Si la cambia, los enlaces de Gemini dejan de
  contarse, y solo se nota en el registro («de Gemini sin poder comprobar»).
- Los enlaces compartidos de otras plataformas (Claude, ChatGPT, AI Studio) pueden tener el mismo problema; no se ha
  mirado.
- Una página que se abre, pero que el navegador no consigue leer entera, conserva el color antiguo del semáforo sin que
  nadie lo sepa. El 29-12-2026 había una («Formudados», desde el 24-12).
- Un enlace que falla unas noches sí y otras no nunca llega a siete seguidas.
- El texto va en castellano, como los demás avisos del semáforo.

## Validación

- `pruebas/test_enlaces.py`, sin red: la cuenta de noches, la vuelta a cero, la noche sin conexión, los avisos por cada
  vía y una sola vez, el modo de prueba, la retirada al mes, el mensaje posterior y el botón (solo Juanjo).
- 29-12-2026, `enlaces.mirar` con enlaces reales: 404 en el de «Elige tu IA»; se abren el artículo de WordPress que el
  navegador daba por cerrado y «Formudados»; un dominio inventado y una dirección de casa, «no responde».
- Sin comprobar todavía con un caso real de siete noches: el primero posible es el 05-01-2027.
