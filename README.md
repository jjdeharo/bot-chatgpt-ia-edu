# Bot de IA Educativa y Karla bot

[Bot de IA Educativa](https://t.me/IAEducativa_bot) (@IAEducativa_bot): bot de Telegram que busca en los grupos
[ChatGPT-IA-edu](https://t.me/ChatGPTedu), [Vibe Coding Educativo](https://t.me/vceduca)
y [EduMedia-IAG](https://t.me/EduMediaIAG) con preguntas en lenguaje natural: quién dijo algo, cuándo y en qué mensaje
(con su enlace), qué documentos de la Biblioteca digital de ChatGPT-IA-edu
tratan un tema y qué recursos hay en el repositorio de Vibe Coding Educativo
(`scripts/repositorio.py`, ADR 0016) y qué ha publicado el [Diario de IA Educativa](https://diarioiaeducativa.github.io/)
(`scripts/hemeroteca.py`, ADR 0030). Explica además el [MIAE](https://jjdeharo.github.io/miae/) y la guía
[Vibe coding responsable](https://vibe-coding-educativo.github.io/vibe-responsable/) con sus textos completos, en los
cinco idiomas y con el enlace de cada apartado: en qué nivel está un uso de la IA, qué licencia poner, cómo
evaluar con la VCER (`scripts/marcos.py`, ADR 0031). Basta con ser miembro de uno de los grupos para buscar en
todos.
También añade documentos a la biblioteca: el miembro le manda el PDF o el EPUB, o el enlace de la página que lo
presenta, y el bot comprueba que encaje, hace su ficha y lo publica (`scripts/fichas.py`). Con el enlace, el bot
descarga el documento; si su web no deja descargarlo a un programa, da su enlace directo para que lo descargue la
persona (`scripts/documento_web.py`, ADR 0035). Si no lo acepta por un motivo en que puede equivocarse, la persona puede pedir una revisión manual, y Juanjo decide con botones (ADR 0050). Y
añade recursos educativos al [catálogo de Vibe Coding Educativo](https://vibe-coding-educativo.github.io/app_edu/):
el miembro le manda el enlace, el bot lee el recurso, comprueba que sea
educativo, que ya se pueda usar en clase, gratuito y con licencia abierta, hace
su ficha y la guarda en el catálogo (`datos/recursos.json` de su repositorio, ADR 0063); con `/misrecursos` los cambia o
los quita, y los cambios también se pueden pedir con sus palabras (`scripts/catalogo.py`). Si lo rechaza por su contenido, quien lo
aporta puede pedir una revisión manual (ADR 0004). Tras el alta, le da sitio en el
[campus](https://vibe-coding-educativo.github.io/app_edu/campus/) del repositorio, y el semáforo de privacidad le hace
la captura (`scripts/campus.py`, ADR 0067); el anuncio en el grupo lleva su dirección en el campus. Si un enlace
pasa siete noches seguidas sin abrirse, se avisa a su autor, y un mes después se retira; Juanjo puede restaurarlo
(`scripts/enlaces.py`, ADR 0080). Cada aportación es solo para los miembros de su grupo.
Si le piden ayuda para enseñar (ideas, consejo, una clase, una rúbrica), la
prepara con lo que se ha compartido en los grupos: cada idea con quién la
compartió, cuándo y el enlace, y aparte lo que añade el bot (ADR 0011).

Entiende capturas de pantalla y notas de voz (ADR 0022). Si no encuentra la respuesta, o la persona
pulsa 👎, ofrece llevar la pregunta al grupo con su nombre, después de enseñarle el mensaje; quien responda
allí a ese mensaje le llega por privado durante una semana (ADR 0023). Habla en castellano, catalán, gallego, euskera o inglés: al principio, en el
idioma del Telegram de cada persona y, en cuanto escribe una frase, en el de
la frase (`scripts/textos.py`, ADR 0005). Las traducciones son automáticas,
hechas con IA, sin revisión profesional.

## Karla bot

[Karla bot](https://t.me/eXeKarlaBot) (@eXeKarlaBot) resuelve dudas sobre
eXeLearning a los miembros del [grupo eXeLearning](https://t.me/exelearning),
por privado y en los mismos cinco idiomas. Responde con lo que se ha dicho en
el grupo y con la documentación del programa (manual, documentación técnica y
complementos), siempre con sus fuentes, y en un lenguaje pensado para el
profesorado. Si la duda es un fallo o una mejora de eXeLearning, busca si ya
hay una incidencia en GitHub y, si la persona lo confirma, la abre; si lo pide, le avisa de cada
respuesta del equipo, de las correcciones propuestas y del cierre (ADR 0021), y solo con su
permiso añade su usuario de Telegram para que el equipo pueda preguntarle (ADR 0084). Lo que no sabe responder lo puede llevar al grupo, como el
otro bot (ADR 0023). Entiende capturas de pantalla y archivos `.elpx` del
proyecto, que resume antes de responder, y lee el código de los estilos que le
mandan, sueltos o dentro del proyecto (ADR 0042). Sustituye
al cuaderno de NotebookLM «Karla - Experta en eXeLearning». Usa el mismo
programa que el Bot de IA Educativa (`scripts/karla.py`, con sus textos en
`scripts/textos_karla.py` y sus instrucciones en `scripts/karla_persona.md`).
Las razones, en los ADR 0008 a 0010 y 0021.

El porqué de cada decisión está en [docs/adr](docs/adr/).

## Vera

[Vera](https://t.me/VeraVCEbot) (@VeraVCEbot) es la IA que cuida la guía
[Vibe coding en marcha](https://vibe-coding-educativo.github.io/vibe-en-marcha/). En el grupo Vibe Coding Educativo
contesta si la nombran y, si una pregunta lleva cinco horas sin respuesta, la contesta ella; en ChatGPT-IA-edu y EduMedia-IAG es una invitada (ADR 0079)
(`scripts/vera.py`, con sus instrucciones en `scripts/vera_persona.md`, ADR 0070). `python vera.py estado` da su gasto. Por privado solo atiende a Juanjo, que puede encargarle cambios en la guía (ADR 0081).

## Cómo funciona

0. `scripts/grupos.py` dice qué grupos hay y lo propio de cada uno; cada
   grupo guarda sus datos en `datos/<grupo>/` (`chatgpt`, `vce`, `edumedia`, `exelearning`).
1. `scripts/exportar.py` descarga los mensajes de cada grupo con la cuenta de
   Juanjo (`--todo` rehace el historial y retira lo borrado).
2. `scripts/pdfs.py` saca el texto de las primeras páginas de los PDF y los EPUB de la
   biblioteca.
   `scripts/imagenes.py` describe con Claude Haiku 5.5 las imágenes nuevas
   (`datos/<grupo>/imagenes/`, ADR 0028).
3. `scripts/indexar.py` calcula el significado de lo nuevo y rehace el índice
   de palabras en `datos/<grupo>/indice/`, también por raíces (ADR 0056).
4. `scripts/bot.py` atiende en Telegram; cada pregunta la resuelve
   `scripts/consultar.py`: Claude Haiku 5.5 busca con las herramientas de
   `scripts/buscador.py` y responde con los enlaces.
5. `scripts/marcos.py` descarga una vez al día el MIAE y la guía Vibe coding responsable de sus repositorios
   de GitHub y los indexa por idiomas en `datos/marcos/` (ADR 0031).
6. `scripts/comunidades.py` cuenta cada día cuántas personas hay en cada grupo y en varios a la vez,
   solo las cifras, para el Diario de IA Educativa (`datos/comunidades/`, ADR 0032).
7. `scripts/karla.py` atiende a Karla bot; `scripts/documentacion.py` trocea por
   apartados la documentación de eXeLearning para que pueda buscar en ella.
8. `scripts/biblioteca_web.py` prepara para la [web de la Biblioteca digital](https://chatgpt-ia-edu.github.io/biblioteca/)
   lo nuevo del tema, con su ficha hecha por Claude Haiku 5.5, y `scripts/biblioteca_publicar.py` lo sube en cuanto
   está: el PDF o el EPUB al almacén y la ficha a la web. Si quien lo aportó lo quita del grupo con el botón del bot, lo
   retira de los dos sitios. La ficha del grupo lleva el enlace a la web y, hasta que funciona,
   un aviso aparte que se borra solo (ADR 0068).

Cada vez que alguien publica algo con un bot, ese bot se lo cuenta a Juanjo
por privado con el enlace, para que pueda verlo: un documento nuevo en la
Biblioteca digital, un recurso nuevo en el repositorio de Vibe Coding
Educativo (no los cambios) o una incidencia abierta en GitHub desde Karla.
Lo que publica él mismo no se avisa, ni las preguntas que alguien lleva al grupo,
que ya ve en el grupo (ADR 0023).

Al acabar el plazo de los avisos de la revisión del repositorio (29-11-2026 y 11-12-2026), el Bot de IA
Educativa vuelve a comprobar lo pendiente y le manda a Juanjo la lista de lo que sigue sin cumplir; solo retira
lo que él confirma, y guarda antes cada ficha para poder devolverla (`scripts/plazos.py`, ADR 0039).

Los viernes a las 18:00, cada bot publica en su grupo un resumen de la semana
(`scripts/resumen_semanal.py`, ADR 0018): Karla, las novedades y dudas resueltas
en eXeLearning; el Bot de IA Educativa, las aplicaciones nuevas del repositorio
en Vibe Coding Educativo.

## Probar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd scripts
../.venv/bin/python exportar.py --todo && ../.venv/bin/python pdfs.py && ../.venv/bin/python indexar.py
../.venv/bin/python marcos.py actualizar   # el MIAE y la guía Vibe coding responsable (ADR 0031)
../.venv/bin/python consultar.py "¿quién habló de evaluar con IA?"
../.venv/bin/python ../pruebas/extremo.py      # las 20 preguntas de prueba (unos 0,04 USD)
cd .. && .venv/bin/python -m unittest pruebas/test_revision.py   # los controles de seguridad (ADR 0019), sin red ni API
```

## En el NAS

`nas/compose.yml`, con el repositorio en `/volume1/docker/bot-chatgpt-ia-edu/repo`
y las credenciales en `/volume1/docker/bot-chatgpt-ia-edu/credenciales`
(`telegram-cuenta.json` y `.session`, `bot-chatgpt-ia-edu.json` con el token
del bot, `anthropic-bot.txt` con la clave de API del espacio de trabajo
«Bot ChatGPT-IA-edu» y `catalogo-vce.json` con la dirección y la clave de la
API del catálogo).

En el NAS, `repo/` es un clon de git. Se despliega desde el portátil con
`desplegar-nas`, después del push: lleva allí el commit, copia
`nas/compose.yml` y reinicia o reconstruye lo que pide `nas/despliegue.conf`.
`desplegar-nas --comprobar` dice qué commit corre en el NAS y si allí se ha
tocado algo.

El Mochuelo, el agente del NAS, hace dos revisiones semanales cuando lo convoca el cartero de Vilamussol: la de las
preguntas sin resolver (`nas/revision.py` y `nas/NORMAS-revision.md`, ADR 0061) y la del spam que se cuela y del uso
de cada regla del antispam (`nas/spam.py` y `nas/NORMAS-spam.md`, ADR 0064).

Las notas de voz las pasa a texto el contenedor `bot-voz` (`scripts/voz.py`, ADR 0022), que corre con
la imagen, el entorno de Python y el modelo faster-whisper «small» del boletín semanal, montados en solo
lectura desde `../boletin-semanal`. Si se para, los bots piden la pregunta por escrito.

La web de la Biblioteca digital la pone al día el contenedor `bot-biblioteca-web`, con su propia imagen
(`nas/Dockerfile.biblioteca`: git, node y Pillow), los clones en `biblioteca-web/` y las credenciales
`github-biblioteca.txt` (token del grupo, solo contenido; caduca el 12-12-2027) (ADR 0068).
`docker logs bot-biblioteca-web` dice qué ha publicado.

Los dos bots y el índice comparten una sola copia del modelo de significado,
en el contenedor `bot-significado` (ADR 0012). Si se para, los bots siguen
contestando, pero buscan solo por palabras. También la usa el Diario de IA
Educativa, desde la misma red de Docker, para comparar lo que publica.

## Si el NAS falla

El bot se puede llevar a cualquier ordenador con Linux y Python 3.11, o con
Docker, en menos de una hora. Lo que no depende del NAS sigue funcionando
mientras tanto: la web del repositorio y sus fichas (GitHub, `datos/recursos.json` de app_edu) y la
Biblioteca digital (Telegram). Lo que se para es el bot.

Qué hay que rehacer y de dónde sale:

| Pieza | De dónde se recupera |
|---|---|
| Código | este repositorio |
| Mensajes, descripciones de las imágenes e índice (`datos/<grupo>/`) | Telegram: `exportar.py --todo`, `pdfs.py`, `imagenes.py` e `indexar.py` (en el portátil, unos 20 minutos VCE, 25 EduMedia-IAG y 45 ChatGPT-IA-edu) |
| Modelo de significado | se descarga solo la primera vez (1,2 GB) |
| Cifras de los grupos para el diario (`datos/comunidades/`) | Telegram: `comunidades.py --ya` (un minuto); las publicadas, también en el repositorio del diario |
| El MIAE y la guía Vibe coding responsable (`datos/marcos/`) | sus repositorios de GitHub: `marcos.py actualizar --forzar` (en el portátil, unos 6 minutos) |
| Dueños de los recursos, gasto de los dos bots y preguntas sin resolver (`catalogo.json`, `estado-bot.json`, `estado-karla.json`, `sin-resolver*.jsonl`, avisos, recursos retirados al acabar su plazo, equipo, revisiones, correos del antiguo formulario del repositorio y uso de las reglas del antispam) | la copia diaria en IONOS: `respaldo/recuperar.sh` |
| Credenciales | ver abajo |

Credenciales, en `~/.config/credenciales/` del portátil, con los mismos nombres que en el NAS:
`bot-chatgpt-ia-edu.json` (token del bot), `telegram-cuenta.json` y
`telegram-cuenta.session` (cuenta de Juanjo, para descargar los mensajes),
`catalogo-vce.json` (el token de GitHub que escribe el catálogo y la clave del Apps Script que manda los correos) y `anthropic-bot.txt` (clave de API de Claude).
La cuenta de Telegram de Juanjo (avisos y `/estado`) va en la variable `JUANJO` del entorno, como en `nas/compose.yml`.
La de la copia (`respaldo-ionos.json`) solo está en el NAS: en la máquina nueva
se genera otra con `NAS_BOT=usuario@máquina respaldo/instalar.sh --testigo`
(cambiando la ruta `CRED_NAS` del guion).

Pasos:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
respaldo/recuperar.sh                       # dueños de los recursos y gasto
cd scripts
../.venv/bin/python exportar.py --todo && ../.venv/bin/python pdfs.py && ../.venv/bin/python indexar.py
ABIERTO=1 ../.venv/bin/python bot.py        # el bot; solo puede haber uno en marcha con el mismo token
```

Con Docker, `nas/compose.yml` sirve tal cual cambiando las rutas de los
volúmenes. Si el NAS vuelve, antes de arrancarlo allí hay que pararlo en la
otra máquina y llevar de vuelta `datos/catalogo.json`, que habrá cambiado.

La copia la manda `scripts/respaldo.py` cada madrugada (tras la pasada
completa de las 3) a `bilateria.org/respaldo-bot-ia-educativa/`, que guarda 30
días y no deja descargar nada desde la web (`respaldo/`). Si falla, el bot
avisa a Juanjo por Telegram.

## Gasto

Cada pregunta cuesta del orden de 0,001–0,003 USD; una ficha de recurso para el repositorio, entre 0,03 y 0,10 USD según el tamaño del recurso (la lee Sonnet entera), y un documento de la Biblioteca, unos 0,06 USD, más 0,001 USD de su ficha para la web. Tiene un tope mensual en la
consola de Claude y otro en el propio bot, que avisa a Juanjo al 80 %; si Anthropic corta por falta de créditos o por el límite de la consola, el bot también le avisa (ADR 0024). No hay cupos a la vista: los cupos por
persona solo entran el día que se gasta más del doble de lo que toca, y quien
hace más de 30 consultas en una hora tiene que esperar (ADR 0006).
Juanjo ve las consultas y el gasto escribiendo `/estado` al bot (solo a él le responde), o con
`docker exec bot-chatgpt-ia-edu python bot.py estado` en el NAS. Del uso solo se
guardan cifras por día, sin separar grupos (ADR 0003), y durante el mes en qué días ha preguntado
cada cuenta, para saber cuántas personas vuelven (ADR 0014). La última respuesta lleva 👍/👎. Las
preguntas que el bot no consigue responder, y las marcadas con 👎, se guardan de forma anónima, sin
nada de quién pregunta, en `datos/sin-resolver.jsonl`, y se borran a los 60 días (ADR 0007). Juanjo las
ve agrupadas por temas, con qué las resolvería, escribiendo `/sinresolver` a cada bot (unos 0,01 USD con
Sonnet; sin gasto con menos de 5), o con `docker exec bot-chatgpt-ia-edu python bot.py sinresolver` y
`docker exec karla-bot python karla.py sinresolver` en el NAS (ADR 0023).

Karla bot usa Claude Sonnet 5.6 hasta un gasto del mes y, a partir de ahí, Claude Haiku 5.5
hasta el día 1, con su propio tope.

## Versiones y pruebas

Cada versión lleva su etiqueta en git (`v1.0.0`, …) y su entrada en [CHANGELOG.md](CHANGELOG.md); la versión que corre se ve en la ayuda de los bots y en `/estado`. En cada push, GitHub Actions compila el código, pasa `ruff` y las pruebas de `pruebas/test_revision.py` (`.github/workflows/pruebas.yml`); no se despliega una versión con el flujo en rojo.

## Licencia

Código: AGPL-3.0-or-later. Imágenes de los bots (`imagen/avatar.jpg`, con su original editable `imagen/avatar.svg`, y, de Karla bot, `docs/imagenes/karla-avatar.jpg`): CC BY-SA 4.0. Hecho por Juan José de Haro con IA
([nivel 4 del MIAE](https://jjdeharo.github.io/miae/?nivel=4)).
