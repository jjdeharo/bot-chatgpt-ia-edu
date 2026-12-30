# 82. Karla y el bot pasan a Sonnet 5.6

Fecha: 2026-12-30 · Estado: aceptado

## Contexto

Juanjo aprobó el 22-12-2026 pasar los agentes del NAS de los 5.5 a los 5.6, con una condición para estos dos bots, que
pagan por uso y hablan con la gente: solo si responden igual o mejor en sus preguntas de prueba. Los precios de Sonnet
5.6 son los de Sonnet 5.5 (2 y 10 USD por millón de tokens; lectura de la caché, 0,10).

## Decisión

- Sonnet 5.6 (`claude-sonnet-5-6`, por su nombre exacto) en todo lo que hacía Sonnet 5.5: las respuestas de Karla y su
  resumen de los viernes, la ayuda para enseñar y su revisión (ADR 0011), las fichas de documentos y recursos (ADR 0002 y
  0004) y los temas sin resolver (ADR 0023).
- Las búsquedas del bot siguen con Haiku 5.5, que no tiene versión nueva. El esfuerzo no cambia.

## Alternativas descartadas

- **Dejar la ayuda para enseñar en Sonnet 5.5**, que cuesta la mitad y contesta antes: la diferencia de calidad es
  clara y se pide pocas veces.

## Consecuencias

- Una pregunta a Karla cuesta 0,05 USD en lugar de 0,03 y tarda 10 segundos en lugar de 7. Con las 44 preguntas de
  diciembre, menos de 1 USD más al mes.
- Una petición de ayuda para enseñar cuesta 0,23 USD en lugar de 0,13 y tarda 75 segundos en lugar de 42, porque hace
  el doble de búsquedas. Los topes de gasto no se tocan.

## Validación

30-12-2026, con el código y los datos de los bots en marcha, sin enviar nada. Cada par de respuestas lo juzgó Claude
Opus 5.6 sin saber de qué modelo era cada una, en orden al azar y con todo lo que los bots habían encontrado.

| Prueba | Mejor 5.6 | Igual | Mejor 5.5 | Falso o sin apoyo, 5.6 / 5.5 | Errores graves, 5.6 / 5.5 |
|---|---|---|---|---|---|
| Karla: 24 preguntas (12 de la comparación de octubre y 12 que no supo resolver) | 16 | 4 | 4 | 4 / 23 | 1 / 6 |
| Ayuda para enseñar: 10 peticiones del ADR 0011 | 10 | 0 | 0 | 3 / 8 | 0 / 2 |
| Cuatro recursos, tres documentos y los temas sin resolver | 3 | 5 | 0 | 3 / 8 | 1 / 3 |

El resumen de los viernes se comparó a la vista, en cuatro semanas: tres quedan iguales o con matices, y en la del 11 al
18 de diciembre el 5.5 no encontró nada y el 5.6, una novedad y una duda resuelta.

## Riesgos

- El juez es de la misma familia que los modelos juzgados y solo hubo una pasada; una respuesta cambia de una vez a otra.
- El error grave de Karla con el 5.6 fue por omisión: no dijo que la 4.0.5 corrige los botones de página en Moodle.
