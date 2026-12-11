# 68. El bot mantiene la web de la Biblioteca digital

Fecha: 2026-12-11 · Estado: aceptado

## Contexto

La web de la Biblioteca digital (https://chatgpt-ia-edu.github.io/biblioteca/, en el repositorio de la web del
grupo, carpeta `biblioteca/`, con su ADR 1 a 5) reúne los documentos del tema Biblioteca digital con su ficha, su
portada y la búsqueda en el texto. Los PDF que se pueden guardar están en almacenes aparte
(`ChatGPT-IA-edu/biblioteca-pdf`, y `-2`… al pasar de 800 MB). Todo sale de
`biblioteca/fuente/documentos.json` con `biblioteca/herramientas/construir.py`.

Juanjo pidió que fuera «escalable y lo más desatendida posible»: que lo que se publica en el tema llegue a la web
sin nadie en medio. El bot ya publica cada documento en el tema con su ficha (ADR de la biblioteca del bot) y solo
adjunta el archivo si la licencia lo permite. Quien lo aporta tiene 48 horas para quitarlo con un botón del bot.

## Decisión

Dos pasos, en dos contenedores, porque el segundo necesita git, node y Pillow, que la imagen de los bots no tiene:

1. **Preparar, en el índice** (`scripts/biblioteca_web.py`, desde `nas/bucle.sh`, cada 15 minutos). Busca en el
   tema lo publicado después del mensaje 55431 que no está en la web (lee `documentos.json` publicado), ni
   preparado, ni hecho: un PDF con su ficha en respuesta, o una ficha sola con «Resumen» y «Licencia» (lo que no
   se puede compartir). Baja el PDF con la cuenta de Telethon; si la ficha solo trae la dirección, la prueba por si
   es un PDF. Claude Haiku 5.5 hace la ficha de la web a partir de la del grupo y del arranque del PDF, con salida
   estructurada: las etiquetas, los temas y las procedencias solo pueden ser los de la web, y dice si es un
   documento (lo que no lo es va a `hechos/` como descartado). Deja `datos/chatgpt/biblioteca-web/pendientes/<id>.json`
   (y `.pdf`). Si el mensaje desaparece del índice (se borró en Telegram), se borra también de pendientes.
2. **Publicar, en `bot-biblioteca-web`** (`scripts/biblioteca_publicar.py`, imagen `nas/Dockerfile.biblioteca`,
   que mira cada minuto si hay algo que hacer). Con lo pendiente, en cuanto está: el PDF que se puede guardar va al
   almacén abierto y a su `catalogo.json`; la entrada, a `documentos.json`; `construir.py` rehace la web; commit y
   push del almacén y después de la web (así la web nunca apunta a un PDF que no está). Lo publicado pasa a
   `hechos/`.
3. **El enlace, en la ficha del grupo, y un aviso hasta que funcione.** Al publicar en el tema, el bot añade a la
   ficha «📖 Léelo en la Sala de lectura» (o «Su ficha», si no se comparte el archivo) con la dirección
   `…/biblioteca/#libro=<id>`, y debajo, aparte, «⏳ Este documento estará en la Sala de lectura en menos de 20
   minutos. Cuando esté disponible, este aviso desaparecerá.», como pidió Juanjo el 11-12-2026. La web se llama
   «Sala de lectura» desde su 1.2.0, para no confundirla con el tema Biblioteca digital (Juanjo, 11-12-2026). Apunta el
   aviso en `biblioteca-web/avisos/<id>.json`, y el servicio lo borra en cuanto el documento sale en el
   `libros.json` publicado, si se ha quitado o descartado, o a las 47 horas (Telegram deja al bot borrar sus
   mensajes 48). El aviso va también entre lo que borra «Quitar». La dirección de la web no cuenta como enlace
   del documento: ni para buscar repetidos (`biblioteca_duplicados.enlaces`) ni para la ficha de la web.
4. **Quitar, si su autor lo quita.** Al pulsar «Quitar» en el privado del bot (puede durante 48 horas), el bot,
   además de borrar los mensajes del grupo, apunta sus números en `datos/chatgpt/biblioteca-web/quitar/`. El
   servicio lo olvida si aún estaba pendiente; si ya estaba en la web, lo saca de la fuente y del almacén y su
   catálogo (el único caso en que se borra un PDF; queda en el historial de git), `construir.py` borra su portada,
   su texto y su rastro en la búsqueda, y se sube primero la web y después el almacén. Solo retira lo que puso el bot (a partir del 55431). Lo que un administrador borre a mano en Telegram se
   quita de la web a mano. Los clones viven en `/volume1/docker/bot-chatgpt-ia-edu/biblioteca-web`.

**Se guarda copia solo con dos síes**: el del modelo, que lee la licencia de la ficha, y el de las expresiones de
`fichas.py` con que el bot decide en el grupo si adjunta el archivo. Si la licencia lo permite pero no hay PDF, va
como enlace con `no_descargable` y la ficha de la web lo explica. El error posible es quedarse corto: se corrige a
mano en la fuente.

**Credenciales**: un token fine-grained de la organización ChatGPT-IA-edu, «biblioteca-nas», con permiso de escribir
contenido solo en la web y en los almacenes (`credenciales/github-biblioteca.txt`; caduca el 12-12-2027). git lo lee del archivo en cada uso: no va en
las direcciones ni en la configuración. Los commits van firmados «Bot de IA Educativa».

**Avisos a Juanjo** por el Bot de IA Educativa, uno por asunto y día: si falla la publicación (se reintenta cada
15 minutos y lo que quedó a medias se deshace), si el almacén pasa de 720 MB o se llena (lo nuevo espera hasta que
se abra el siguiente) y un mes antes de que caduque el token.

**Gasto**: unos 0,001 USD por documento con Haiku, con un tope propio de 1 USD al mes
(`biblioteca-web/gasto.json`) que solo frena un error.

**Sin copia en Hugging Face.** Al principio el servicio mantenía también una copia de los PDF en Hugging Face
(`ChatGPT-IA-edu/biblioteca`), que quedó de cuando se pensó guardarlos allí. Juanjo la quitó el 11-12-2026 («Quita
lo de hugging face»): los PDF ya están en GitHub y en el propio tema de Telegram, y la copia solo añadía una clave y
un paso más que podía fallar. Se borraron la copia, su clave del NAS y el código que la ponía al día.

## Evidencia

- **Cuánto tarda un documento en verse en la web**, medido por partes el 11-12-2026 (aún sin un documento real de
  punta a punta): la pasada del índice es a las :02, :17, :32 y :47 y dura unos 10 s sin nada nuevo; la ficha con
  Claude Haiku, unos segundos; el servicio mira cada minuto, y GitHub Pages tarda de 1,5 a 2 minutos en publicar esta
  web (las siete últimas publicaciones). Como mucho, unos 19 minutos; de media, unos 11. De ahí «menos de 20
  minutos» en el aviso (antes decía «unos 30», sin medir).

- Ficha probada el 11-12-2026 con dos documentos ya revisados a mano, desde el NAS (`--probar ID`): en el 55430
  (Generalitat, CC BY 4.0) coinciden tema, procedencia (`cataluna`), licencia y veredicto; en el 54810 (AEPD)
  coinciden tema y procedencia (`estado`) y el bot da `solo_enlace`, porque la ficha del grupo dice que no se puede
  compartir, mientras que el aviso legal de la AEPD sí la da CC BY-NC-SA para sus guías: el error aceptado. La
  primera versión del esquema confundía la Generalitat con el Estado y cortaba el título corto a media palabra; se
  corrigió con ejemplos en el esquema y un corte por palabras. 0,0008 USD cada ficha.
- Publicación probada en el NAS con un documento de prueba y `--sin-subir`: el PDF y el catálogo en un commit del
  almacén, la entrada, la portada, el texto y la búsqueda en otro de la web. Al principio un documento nuevo
  reescribía los 1.189 archivos de la búsqueda; desde la 1.1.2 de la biblioteca el índice va por número de
  documento y toca solo los trozos de sus palabras (134 archivos en la prueba).

## Consecuencias

- Al principio la web esperaba las 48 horas del plazo para quitarlo; Juanjo prefirió que saliera al momento y que
  el bot lo retirara si su autor lo quita (11-12-2026: «Q lo haga el bot»). Ahora la web lo recoge en el cuarto de
  hora del índice, más un minuto, más lo que tarde GitHub Pages (de uno a ocho minutos).
- Quien edite la fuente a mano tiene que hacer `git pull` antes.
- Lo anterior al 55431 se cargó a mano en la primera versión de la web, también las aportaciones que eran solo un
  enlace (revisadas por agentes el 11-12-2026).
- Si el token caduca y no se renueva, el bot avisa y lo pendiente se queda en `pendientes/` sin perderse.
