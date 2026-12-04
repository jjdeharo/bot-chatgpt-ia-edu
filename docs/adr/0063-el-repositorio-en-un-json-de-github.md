# 63. El repositorio de recursos, en un JSON de GitHub

Fecha: 2026-12-04 · Estado: aceptado (sustituye la escritura en la hoja de los ADR 0004 y 0053)

## Contexto

El bot daba de alta, cambiaba y quitaba los recursos del Repositorio de Vibe Coding Educativo escribiendo en una
hoja de cálculo de Google, a través de la API de Apps Script del propio repositorio (ADR 0004, `gas/api.js` de
Vibe-Coding-Educativo/app_edu), y el semáforo de privacidad escribía allí el color de cada noche (ADR 0053). La web,
sus estadísticas y la pasada del semáforo leían la hoja publicada en CSV. Juanjo pidió el 24-11-2026 ver si la hoja
se podía sustituir por un JSON y lo encargó el 04-12-2026 («hazlo ahora»), tras recomendarle hacerlo entero: menos
dependencia de Google, historial de cada cambio y una pieza menos que mantener.

## Decisión

El repositorio es `datos/recursos.json` de app_edu (su ADR 0003 describe el formato y la web). Aquí:

- `scripts/catalogo_datos.py` lo lee y lo escribe con la API de contenidos de GitHub y un token de grano fino
  («bot-catalogo-vce», dueño Vibe-Coding-Educativo, solo app_edu, contenido de lectura y escritura), en la clave
  `github` de `catalogo-vce.json`. Cada cambio es un commit con el sha que se leyó; si otro ha escrito entretanto
  (409), vuelve a leer y aplica el cambio sobre lo nuevo, hasta cuatro veces. Las lecturas llevan ETag: si no ha
  cambiado, GitHub responde 304, que no gasta del cupo. Solo usa la biblioteca estándar, porque lo importa también
  el semáforo, que corre con la imagen del boletín.
- Hacia el resto del bot, cada recurso sigue siendo una fila con los nombres de columna de la antigua hoja, como la
  daba la API («Título de la aplicación», «Marca temporal»…): `catalogo.Catalogo` (antes `Hoja`) tiene los mismos
  métodos, y nada más del bot ha cambiado de forma. Las reglas son las de `api.gs`: no hay dos recursos con el mismo
  enlace (sin distinguir mayúsculas ni la barra final), un cambio conserva la fecha de alta, si cambia el enlace el
  semáforo vuelve a «pendiente», salvo el que traiga la ficha, y una baja quita todos los que tengan ese enlace.
- Los correos de quienes usaron el antiguo formulario (326 enlaces, 41 direcciones), que estaban en Propiedades del
  Apps Script, pasan a `datos/correos_formulario.json` ({enlace normalizado: correo}), que no se publica: se añaden a
  cada fila al leer, siguen al recurso si cambia de enlace, se quitan con la baja y vuelven si se restaura un
  retirado (ADR 0039; antes había que ponerlo a mano en el Apps Script). Entra en la copia diaria de IONOS.
- Para escribirles hace falta la cuenta de Juanjo, así que el Apps Script se queda solo con la acción `correo`
  (`catalogo_datos.enviar_correo`), que solo manda a las direcciones del antiguo formulario. El código de
  `/misrecursos` lo redacta ahora el bot, con el mismo texto que tenía `api.gs`; los avisos del semáforo, igual.

## Alternativas descartadas

- **Clave de despliegue y `git push` desde los contenedores.** Se puede crear sin que Juanjo intervenga, pero obliga
  a tener git y un clon en los dos contenedores (en el del semáforo no hay git) y a resolver los choques con
  `git pull`. La API de contenidos hace lo mismo con unas líneas de Python.
- **Un token del usuario con acceso a todo** (el de `gh` del NAS). Un bot abierto a los grupos no debe llevar una
  clave que pueda escribir en todos los repositorios de Juanjo: este solo puede tocar app_edu.
- **Mantener la hoja como copia sincronizada.** Serían dos fuentes que pueden discrepar; la hoja queda como archivo.

## Consecuencias

- El token caduca el 05-12-2027 (la organización no deja más de 366 días): hay que renovarlo antes y poner el nuevo
  en `catalogo-vce.json` del portátil y del NAS (`/volume1/docker/bot-chatgpt-ia-edu/credenciales/`). Si caduca, las
  altas y los cambios fallan con un error 401 y el bot lo dice como cualquier otro error del catálogo; la web sigue
  funcionando.
- Lo que el bot publica tarda en verse en la web lo que tarda GitHub Actions en publicarla (menos de un minuto).
- `pasada --sin-hoja` del semáforo pasa a llamarse `--sin-escribir`.

## Evidencia

- API de contenidos de GitHub: `PUT /repos/{owner}/{repo}/contents/{path}` exige el `sha` vigente y responde 409 si
  no lo es; `GET` da el contenido en base64 hasta 1 MB (el archivo ocupa unos 550 KB) y, por encima, se lee el blob.
- Las reglas copiadas de `api.gs` en su versión 7 (commit 405b657 de app_edu).

## Riesgos y limitaciones

- Si GitHub no responde, el bot no puede dar de alta ni cambiar recursos en ese momento; antes pasaba lo mismo con
  Google.
- Una edición a mano en GitHub con un JSON mal formado dejaría sin datos a la web y al bot hasta corregirla.

## Validación

04-12-2026:

- `pruebas/test_catalogo_datos.py`, con un GitHub simulado: alta, cambio, cambio de enlace con su correo, baja,
  semáforo, lectura con 304 y dos escrituras a la vez (la segunda se repite sin perder la primera). Las 305 pruebas
  anteriores siguen pasando sin cambios.
- Contra GitHub de verdad, en una rama de pruebas de app_edu: alta, licencia, semáforo, cambio de enlace (semáforo
  vuelto a «pendiente») y baja, con un commit cada vez, y el archivo quedó idéntico al de partida. Con el token nuevo,
  un alta y una baja.
- Las 383 fichas de la hoja pasaron al JSON con los mismos valores y fechas; el resto de la validación de la web está
  en el ADR 0003 de app_edu.
