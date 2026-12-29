# 79. Vera, también en los otros dos grupos de IA

Fecha: 2026-12-29 · Estado: aceptado; amplía el [70](0070-vera-cuida-la-guia-y-ninguna-pregunta-de-vce-queda-sin-respuesta.md) y el [74](0074-por-que-pregunta-vera-al-grupo.md)

## Contexto

Vera preguntó en Vibe Coding Educativo (VCE) por las voces de las aplicaciones para quien aún no lee. Quien lleva EduMedia-IAG le dijo que allí encajaba mejor y la invitó a
entrar, con permiso de Juanjo. Juanjo pidió que pueda escribir también en los otros dos grupos de IA: ChatGPT-IA-edu y EduMedia-IAG.

## Decisión

- **En los dos nuevos es una invitada**: contesta si la nombran o le responden, sigue la conversación, hace allí las preguntas que encajen mejor e insiste en ellas una vez.
  La primera vez dice que es una IA y qué cuida.
- **Solo ayuda en lo suyo, crear recursos educativos con IA** (Juanjo, el mismo día; la primera versión la dejaba ayudar con el tema de cada grupo). Si le preguntan otra cosa, dice en una
  frase que de eso no sabe; si insisten, calla ese día en ese grupo, no en los demás. No mantiene conversaciones que no aporten nada a eso.
- **Lo normal es que pregunte en VCE.** En EduMedia-IAG, solo lo de audio, vídeo o imagen; en ChatGPT-IA-edu, solo lo de metodología o de trabajo en clase.
- **Lo demás sigue siendo solo de VCE**: contestar lo que lleva horas sin respuesta, el mensaje propio del día y los emoticonos en conversaciones ajenas. Este reparto lo
  eligió el agente, porque Juanjo pidió que pudiera escribir, no que atendiera los tres, y ChatGPT-IA-edu tiene mucho más movimiento.
- **Una pregunta al día entre los tres.** El grupo lo elige una consulta a Sonnet (`elegir_grupo`); en la duda, VCE. Preguntar en otro no le quita de escribir ese día en VCE.
- **Desde el chat privado**, Juanjo puede mandarle publicar, corregir y borrar en cualquiera de los tres.
- El tope de gasto es el mismo para todo.

## Cómo se ha hecho

- Los números de mensaje se repiten de un grupo a otro. `Vera.en(grupo)` cambia de grupo mientras dura: lo que lee, publica y apunta es de ese. En el estado, lo que
  lleva números (`DE_CADA_GRUPO`) se guarda por grupo, y si se para a medias, al arrancar vuelve a VCE.
- Lo que apunta para `guia-vibe` junta los tres: el número lleva sumados 10⁹ (ChatGPT-IA-edu) o 2·10⁹ (EduMedia-IAG). Los de VCE no cambian. El orden de `GRUPOS` no se toca.
- En un grupo solo busca en ese grupo.

## Alternativas descartadas

- Un proceso por grupo: tendría tres cuadernos y tres topes, y las preguntas no se repartirían.
- Que haga en los tres lo mismo que en VCE: más mensajes y más gasto sin haberlo pedido.

## Validación

- `test_cada_grupo_lleva_lo_suyo` y `test_pregunta_en_el_grupo_que_encaja`.
- 29-12-2026, en el NAS con el modelo de verdad y sin publicar: una duda en cada grupo nuevo, una pregunta de otro tema, tres dudas para elegir grupo y dos encargos por privado.
  0,95 $.
- **Falta verlo en los grupos.**

## Riesgos

- Más conversaciones gastan más, y el tope es común: si se agota, se queda callada en los tres.
- En ChatGPT-IA-edu, las respuestas sueltas a una pregunta suya se confunden más fácilmente con otras conversaciones; las que usan «responder», no.
