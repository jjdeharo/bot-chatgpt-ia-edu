# 78. Vera publica por orden de Juanjo e insiste una vez

Fecha: 2026-12-29 · Estado: aceptado; cambia en parte el [70](0070-vera-cuida-la-guia-y-ninguna-pregunta-de-vce-queda-sin-respuesta.md)

## Contexto

Nadie contestó a una pregunta de Vera, y Juanjo le aconsejó por privado volver a pedir respuesta citándola, «con prudencia». Se lo apuntó, pero no podía hacerlo: ningún
paso suyo cita una pregunta propia. Le dijo «hazlo» y «hazlo tú ahora», y las dos veces contestó que desde ese chat no podía escribir en el grupo. Juanjo pidió arreglarlo.

## Decisión

- **Publica en el grupo si Juanjo se lo ordena por privado** (`publicar_en_grupo`), citando un mensaje si hace falta. La herramienta solo existe en ese chat, vale para un
  mensaje por orden y pasa por `comprobar`, como todo lo que sale. Lo reenviado, el grupo y las páginas web no son órdenes, y pedir un borrador u opinión tampoco.
- **Insiste por su cuenta** (`insistir`): si a los dos días no ha contestado nadie, vuelve a pedir respuesta citando su pregunta. Una vez por pregunta, en su horario, y
  ocupa lo suyo de ese día: no publica además otra pregunta. Si no es buen momento o ya está contestada, calla. Si ha insistido por orden de Juanjo, no lo repite.
- Tras insistir, vuelven a valer dos días las respuestas sueltas que no citan la pregunta.
- **Corrige y borra sus mensajes por orden de Juanjo** (`corregir_mensaje`, `borrar_mensaje`; aprobado por él el mismo día, al ver dos mensajes repetidos porque ella no podía
  quitar el primero). Solo los suyos y solo desde ese chat. Mejor corregir en su sitio, que conserva las respuestas; si pide borrar y volver a publicar, primero borra, y si
  no puede, no publica el segundo. Telegram no deja que un bot borre lo que tiene más de 48 horas.
- **Lee y cambia los dos textos de su perfil de Telegram por orden de Juanjo** (`ver_perfil`, `cambiar_perfil`; la propuso ella y él la encargó el mismo día): el de su ficha
  (120 caracteres) y el que sale al abrir un chat con ella (512), en general o para un idioma. Solo desde ese chat. Pasan por `comprobar`, aunque aquí sí puede nombrar
  sus grupos con arroba. Tras cambiarlo lo vuelve a leer, y el texto anterior queda en el registro.
- Guarda sus últimos veinte mensajes en su estado, para encontrarlos aunque se reinicie antes de que lleguen al índice.

Los dos días y la única vez los eligió el agente que lo programó, a partir de «con prudencia».

## Alternativas descartadas

- Que siga dando el texto para que lo publique Juanjo: la pregunta es de Vera, y él pidió que lo hiciera ella.
- Dejar que la lección de la libreta baste: solo cambia cómo escribe, no lo que puede hacer.

## Validación

- `pruebas/test_vera.py`: `test_publica_en_el_grupo_solo_si_se_lo_manda_juanjo` y `test_insiste_una_vez_en_lo_que_nadie_contesta`.
- 29-12-2026, en el NAS con el modelo de verdad, en una copia y sin publicar: ante la orden publica el texto que ya habían visto, citando la pregunta; ante una
  consulta, una opinión o un borrador no publica; y al decirle «publícalo pero más corto», publica el borrador acortado. 0,59 $ las seis consultas.
- `test_corrige_y_borra_solo_lo_suyo_y_por_orden`. Con el modelo de verdad y sin tocar el grupo (0,66 $): borra y publica en ese orden, corrige en su sitio, y se niega con un mensaje
  ajeno o de más de 48 horas. Los dos métodos de Telegram, comprobados en el chat privado con Juanjo; **en el grupo, aún no**.
- `test_cambia_su_perfil_solo_por_orden`. En Telegram, poniendo los dos textos generales que ya había; las versiones por idioma, **solo leídas**. Con el modelo de verdad y sin
  tocar el perfil (0,16 $): ante la orden pone el texto ya visto, y ante una consulta no cambia nada.

## Riesgos

- Que tome por orden algo que no lo es. Se ha probado con pocos casos; Juanjo ve el enlace al momento y puede borrar el mensaje.
