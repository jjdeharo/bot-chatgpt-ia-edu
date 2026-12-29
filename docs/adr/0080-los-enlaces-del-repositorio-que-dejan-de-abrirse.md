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
contarle solo a él los rechazos del servidor. Juanjo dijo que sí.

## Decisión

- `scripts/enlaces.py`, con la pasada que ya existe: no se abre nada de más. Lo que falla en el navegador se vuelve a
  pedir de forma sencilla, sin navegador; si así se abre, no cuenta. Quedan fuera las falsas alarmas de WordPress y las
  páginas que tardan demasiado en el navegador.
- Dos clases: **roto** (404, 410, error 5xx o sin respuesta) y **rechazo** (los demás 4xx).
- **A las 7 noches seguidas**, un aviso a su autor (por Telegram si el recurso está ligado a su cuenta; si no, por el
  correo del antiguo formulario) y otro a Juanjo, que dice por qué vía ha salido. Un rechazo, solo a Juanjo.
- **30 días después del aviso**, si no ha dejado de fallar ninguna noche, Juanjo recibe la pregunta con «Retirarlo» y
  «Dejarlo». Los rechazos no se preguntan. «Dejarlo» vale mientras siga igual.
- Al retirar, la ficha se guarda antes entera en `datos/retirados.json` (`plazos.quitar`, la misma función que el final
  de los plazos) y se devuelve con `avisos.py restaurar URL`. Antes se vuelve a mirar el enlace: si se abre, se queda.
- Una noche en que el enlace se abre pone la cuenta a cero.
- Si una noche falla más del 10 % del repositorio, no cuenta: el problema está en el NAS o en su conexión.
- Los mensajes salen a las 9:00, no a las 3:30, y antes de cada uno se vuelve a mirar el enlace.
- `AVISOS_ENLACES`, en `nas/compose.yml`, vale lo mismo que `AVISOS_SEMAFORO`: `autores`, `juanjo` o vacío. Empieza en
  `juanjo`, hasta que él apruebe el texto que reciben los autores.
- La cuenta la escribe solo el contenedor del semáforo, en `datos/semaforo/enlaces.json`; el bot la lee al pulsar un
  botón. Así dos contenedores no escriben el mismo archivo.

## Alternativas descartadas

- Avisar la primera noche: un servidor caído unas horas daría avisos inútiles.
- Retirar sin preguntar: Juanjo quiere confirmar cada retirada de enlaces rotos (ADR 0039).
- Usar `avisos.json` y sus plazos (ADR 0013): van por fechas fijas y con «Ya lo he corregido»; aquí la corrección se
  nota sola a la noche siguiente.

## Riesgos y limitaciones

- Una página que responde bien pero ya no es la aplicación (un dominio caducado con publicidad, un «no encontrado» con
  código 200) no se detecta.
- Una página que se abre, pero que el navegador no consigue leer entera, conserva el color antiguo del semáforo sin que
  nadie lo sepa. El 29-12-2026 había una («Formudados», desde el 24-12).
- Un enlace que falla unas noches sí y otras no nunca llega a siete seguidas.
- El texto va en castellano, como los demás avisos del semáforo.

## Validación

- `pruebas/test_enlaces.py`, sin red: la cuenta de noches, la vuelta a cero, la noche sin conexión, los avisos por cada
  vía y una sola vez, el modo de prueba, la pregunta al mes, los botones (solo Juanjo), la retirada y la devolución.
- 29-12-2026, `enlaces.mirar` con enlaces reales: 404 en el de «Elige tu IA»; se abren el artículo de WordPress que el
  navegador daba por cerrado y «Formudados»; un dominio inventado y una dirección de casa, «no responde».
- Sin comprobar todavía con un caso real de siete noches: el primero posible es el 05-01-2027.
