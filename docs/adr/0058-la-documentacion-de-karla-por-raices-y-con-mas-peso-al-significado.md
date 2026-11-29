# 58. La documentación de Karla, por raíces y con más peso para el significado

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

Karla busca en la documentación de eXeLearning por significado y por palabras, fundidos con el mismo peso (ADR 0001).
El ADR 0056 llevó las raíces a la búsqueda en los mensajes y dejó la documentación como estaba porque, medido con el
título de cada apartado como pregunta, no compensaba. Juanjo lo puso en duda: «hay problemas que se pueden enunciar
de forma muy diferente para la misma solución» (29-11-2026). Tenía razón: preguntar con el título de un apartado
repite sus palabras y cualquier buscador acierta, así que esa prueba no medía lo que importa. Pidió además probar con
las preguntas que Karla no supo responder, para ver si se había dejado alguna respuesta, y aprobó el cambio con los
datos delante («hazlo»).

## Decisión

- **El índice de la documentación guarda las raíces** (`documentacion.py indexar`, con `buscador.crear_raices()`),
  igual que el de los mensajes. Un índice sin ellas se rehace en la siguiente pasada aunque no haya nada nuevo,
  reutilizando todos los vectores; uno anterior sigue buscando como antes.
- **Las palabras pesan 0,3 frente al significado** (`PESO_PALABRAS`) al fundir los dos órdenes. Con el peso de antes,
  el orden por palabras empeoraba lo que encontraba el de significado; con 0,3 aporta lo que solo encuentran las
  palabras (nombres de archivos, comandos) sin estorbar.

## Alternativas descartadas

- **Solo significado**: acierta casi lo mismo, pero pierde lo que solo comparte un término técnico exacto.
- **Raíces con el peso de antes**: mejor que lo que había, peor que con 0,3 (ver la tabla).

## Cómo se validó

1. **Problemas contados con otras palabras.** Un agente aparte (Sonnet 5.5), que solo vio el texto de 60 apartados
   (de 5 documentos: el manual 4.0.6, la guía REA, HackeXe4, las recetas probadas y los estilos), escribió para cada
   uno dos preguntas de docente: una sin las palabras del apartado («otras») y otra corriente; descartó uno que no
   resolvía nada. El apartado correcto entre los 8 que recibe Karla, de 59:

   | Forma de buscar | Con otras palabras | Corrientes | Corrientes, el primero |
   |---|---|---|---|
   | Antes (palabras sin raíces, mismo peso) | 34 | 49 | 28 |
   | Raíces, mismo peso | 37 | 52 | 35 |
   | Raíces, peso 0,5 | 40 | 51 | 34 |
   | **Raíces, peso 0,3** | **41** | **53** | **35** |
   | Solo significado | 38 | 53 | 36 |

   Repetido con el código final sobre una copia del índice rehecha en el NAS: 34 → 41 y 49 → 53.
2. **Las 24 preguntas que Karla no resolvió** del 5 al 27-11-2026 (`datos/sin-resolver-karla.jsonl`, sin las que solo
   traían un archivo y con las de seguimiento unidas a la suya). Otro agente (Sonnet 5.5) juzgó, sin saber de qué
   buscador salía cada uno, si alguno de los apartados que daban los buscadores respondía. En 12 la documentación no
   tiene nada y en 6 solo ayuda en parte. En 6 responde hoy, pero en 5 de ellas con recetas y un documento de iconos
   que se escribieron el 14-11 a partir de esas mismas preguntas (`memoria-telegram`, `fuentes/exelearning-recetas-
   probadas.md` y `scripts/exelearning.py`): entonces no estaban. Hoy, la de los iconos del estilo NEO quedaba en el
   puesto 10, fuera de los 8; con el cambio, en el 4. En la otra, los ejemplos de materiales tipo libro, la ficha del
   estilo Libro de HackeXe4 ya existía y sale la primera con cualquier forma de buscar; Karla la había dado en la
   pregunta anterior de la misma conversación («El ciclo del agua») y la volvió a citar, así que respondió bien,
   aunque marcó la pregunta como no resuelta. (Corregido el 29-11-2026: este ADR decía al principio que no la usó.)

Las pruebas sin red están en `pruebas/test_documentacion_raices.py`.
