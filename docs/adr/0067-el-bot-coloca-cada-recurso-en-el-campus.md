# 67. El bot coloca cada recurso en el campus

Fecha: 2026-12-08 · Estado: aceptado

## Contexto

El repositorio de Vibe Coding Educativo tiene desde su versión 1.15.0 una segunda vista, el campus (`campus/` de
app_edu, su ADR 0004): una calle con un edificio por tema, aulas y paredes de las que cuelgan los recursos, cada uno
con su captura. En qué pared cuelga cada recurso lo dice `campus/clasificacion.json`, que no sale de la ficha: el
reparto inicial de los 388 recursos lo hizo una IA una sola vez. Faltaba decidir quién coloca y captura lo que se
da de alta después. Juanjo lo decidió el 08-12-2026: «que lo haga el bot».

## Decisión

`scripts/campus.py`, con dos trabajos que hacen dos contenedores, porque uno tiene a Claude y el otro, el navegador:

1. **Colocar, el bot.** Tras cada alta (y tras un cambio de enlace), en un hilo aparte, `colocar()` busca los
   recursos del repositorio que no están en la clasificación y pide a Claude, para cada uno, su pared y su nombre
   corto. La respuesta va con esquema: la pared es una de las que existen, y lo que no lo sea no se guarda. Coloca
   todo lo que encuentre, no solo lo recién dado de alta: así se recupera solo lo de un alta que fallara o lo
   añadido a mano. Con más de 15 sin colocar no hace nada: eso no es un alta, es que algo se ha roto.
2. **Capturar y limpiar, el semáforo.** El recurso queda con la captura «pendiente». El bot llama a `POST /campus`
   del semáforo (ADR 0053), que abre cada pendiente con las mismas protecciones que al evaluar (solo direcciones
   públicas, 75 s como mucho), le hace una captura de 640 × 400 en WebP y la guarda. Lo repite cada noche, después de
   la pasada, y entonces quita también de la clasificación y de las capturas lo que se ha dado de baja. Si la
   aplicación solo se ve con una cuenta (Gemini, AI Studio), queda anotada como «cuenta» y no se vuelve a intentar.
3. **Un commit por cambio**, como en el catálogo (ADR 0063): «Campus: «Título», a Edificio › Aula» al colocar, con
   la API de contenidos, y «Campus: 1 captura, 1 baja» al poner al día, con la API de objetos de git, que deja
   subir las imágenes y la clasificación en un solo commit. Si otro escribe a la vez, se vuelve a leer y se repite.
4. **Nada bloquea el alta.** El recurso se publica como siempre; si Claude, el semáforo o GitHub fallan, espera en
   el edificio de «Novedades» del campus, que enseña todo lo que no tiene sitio, y se coloca con el alta siguiente.
   Sin campus publicado (no existe la clasificación), nada de esto hace nada.
5. **El bot no cambia la estructura**: no crea edificios, aulas ni paredes, ni mueve lo ya colocado. Eso se hace a
   mano en el archivo.
6. **El anuncio lleva su sitio en el campus** (1.50.0, lo pidió Juanjo el 11-12-2026, como el enlace de la Biblioteca
   digital, ADR 0068). Debajo del enlace del recurso, en el anuncio de «¡Comparte tu App!» (también en el texto que
   se le da a quien lo publica con su cuenta), la dirección corta del campus, `campus/#<clave>` (campus 1.32.0): lleva
   a su pared esté donde esté, también en «Novedades», así que vale desde el primer momento y aunque un día se cambie
   de pared. La clave se saca del repositorio por el enlace del recurso; si no se puede, el anuncio sale sin ella.
   Si, al publicar el anuncio, la web aún no sirve el recurso (`datos/recursos.json` publicado, que es lo que lee el
   campus), el bot pone debajo un aviso, «Estará en el campus en uno o dos minutos…», lo apunta en
   `datos/avisos-campus/<anuncio>.json` y, en su bucle, cada 30 s como mucho, lo borra en cuanto la web lo sirve; a
   las 47 horas, en todo caso, porque a las 48 Telegram ya no le deja. Si su autor quita el anuncio, se quita también
   el aviso. Casi nunca hace falta: el anuncio sale cuando la persona ya ha aprobado el texto, después del alta.
7. **El anuncio lleva a las dos vistas del repositorio, y no al recurso** (1.71.0, lo pidió Juanjo el 30-12-2026).
   Sustituye los enlaces del punto 6; lo demás (el aviso, la clave) sigue igual. Primero, la calle, `calle/#<clave>`,
   que abre la ficha; después, la lista con solo ese recurso, `?solo=<clave en base 36>` (ADR 0009 de `app_edu`), más
   corto que `?ids=<enlace>` y sin la dirección del recurso a la vista. Si no se puede sacar la clave, las dos páginas
   generales. Vale también para el texto que se le da a quien lo publica con su cuenta.
   Desde la 1.71.1 (31-12-2026) la lista se llama «catálogo», como en la web, y su enlace general es `?vista=catalogo`,
   porque la dirección sola abre la calle (ADR 0011 de `app_edu`).

## Evidencia

- **Cuánto acierta**, medido el 08-12-2026 con 30 recursos ya colocados, quitando cada uno y pidiendo su sitio: la
  misma aula en 25 con Claude Sonnet 5.5 (el modelo de las fichas) y en 22 con Haiku 5.5. Los demás quedaron en
  sitios defendibles (un lanzador de dados, en «Sorteos» en vez de en «Probabilidad»). Se usa Sonnet: unos 0,03 USD
  por alta, que se apuntan en el gasto del bot.
- **El nombre corto** de Claude es mejor que cortar el título por el primer «:» («Monotonía de funciones
  exponenciales» y no «Práctica Interactiva»), pero no siempre igual que el que pondría una persona. Solo se guarda
  si cabe en el cuadro (46 caracteres) y es distinto del que sale del título.
- **De punta a punta**, el mismo día, en una rama de pruebas de app_edu (`CATALOGO_RAMA`): el bot colocó dos
  recursos (0,05 USD) y el contenedor del semáforo, con este código, hizo la captura de uno en 21 s y anotó el otro,
  de Gemini, como «cuenta», todo en un commit. La clave de GitHub del catálogo, que solo puede escribir en ese
  repositorio, vale también para la API de objetos de git.
- `pruebas/test_campus.py`: 16 pruebas con un GitHub de mentira, sin red, sin Claude y sin navegador.
- **Cuánto tarda una alta en verse en el campus**, medido el 11-12-2026 con las cinco últimas (del 08 al
  10-12-2026), desde el commit del alta hasta que termina la publicación de GitHub Pages que ya la lleva colocada: de
  35 a 61 s. El commit del campus llega de 5 a 7 s después del alta y cancela la publicación del alta; lo publicado se
  sirvió al momento, sin copias viejas (la versión 1.32.0 del campus, 24 s después de su commit). De ahí «uno o dos
  minutos» en el aviso.
- `pruebas/test_memoria_programa.py` (`SitioEnElCampus`): el enlace, el anuncio sin él si falla el repositorio, sin
  aviso si ya está publicado, el aviso que se borra al publicarse o a las 47 horas y el que se quita con el anuncio.

## Riesgos

- Un recurso mal colocado no se corrige solo: alguien tiene que verlo y moverlo a mano. El campus lo dice en sus
  créditos.
- Una pared puede llenarse: partirla es un cambio de estructura, a mano.
- Las capturas las guarda GitHub en el repositorio (unos 15 KB cada una): con miles habría que pensarlo otra vez.
- Si una aplicación cambia de aspecto, su captura no se rehace sola; solo al cambiar de enlace.
