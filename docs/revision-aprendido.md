# Lo aprendido en las revisiones semanales

Lo que el Mochuelo (o quien revise) ha aprendido sobre cómo investigar y probar las preguntas sin resolver, para no
redescubrirlo (ADR 0061). Lo lee cada revisión antes de empezar. Una línea por cosa, con la fecha.

- 02-12-2026 · En eXeLearning 4.0.6, la opción `--theme` de `elp:export` se ignora: el estilo se cambia en el
  proyecto (`content.xml` y carpeta `theme/`), que es lo que hace `nas/exe-exportar.py`.
- 02-12-2026 · Sin `bun run bundle:vendor`, la exportación sale sin jQuery ni Bootstrap y el `style.js` de los
  estilos no se ejecuta: el menú parece roto sin estarlo. `nas/pruebas-exelearning.sh` ya lo hace.
- 02-12-2026 · Las reglas de color del menú no se aplican en Flux, Neo y Zen sin `!important`: sus estilos ya las
  fuerzan. Probar siempre la receta en los once estilos oficiales, no solo en Base.
- 02-12-2026 · Una receta dice exactamente dónde se probó (exportación web, en Chromium y Firefox) y dónde no (vista
  previa del programa, modo oscuro, SCORM, ePub…): Karla repite lo que dice la receta, y si la receta exagera, ella
  también.
- 02-12-2026 · Una respuesta corta suelta («La api va de pago por uso») puede contestar a algo escrito horas antes:
  por eso `leer_hilo` da los mensajes anteriores del tema (ADR 0060).
- 15-12-2026 · Para las preguntas del Bot de IA Educativa basta, casi siempre, con buscar a mano: `grep` en el
  archivo de los tres grupos (`/volume1/docker/memoria-telegram/repo/salida/*/conversacion-AAAA-MM.md`, sin enlaces)
  y, para el enlace del mensaje, `~/.claude/skills/telegram/tg.py buscar --texto "…"`. Las apps del repositorio, en
  https://vibe-coding-educativo.github.io/app_edu/datos/recursos.json (buscar solo en título y descripción).
- 15-12-2026 · Que el bot no encuentre algo una vez no lo hace un fallo fijo: la pregunta del RAG, repetida, sí dio
  con el artículo que se le escapó la primera. Repetirla siempre antes de proponer un cambio.
