# 81. Vera encarga cambios de la guía por orden de Juanjo

Fecha: 2026-12-29 · Estado: aceptado; completa el [78](0078-vera-publica-por-orden-de-juanjo-e-insiste-una-vez.md)

## Contexto

Juanjo pidió a Vera un apartado para la guía y ella lo apuntó para el sábado. Al contestarle «No, ahora», escribió el borrador, pero le dijo que desde ese chat no podía publicarlo y que la herramienta
le había dado error. Era `apuntar_sugerencia`, que solo vale para lo que propone alguien del grupo: en el chat privado se le ofrecía y fallaba siempre. Además, de lo hablado se guardaban 1500 caracteres por
mensaje, así que al aprobar un borrador largo ya no lo habría tenido entero.

## Decisión

- **`encargar_cambio`**, solo en el chat privado y solo si Juanjo lo pide o lo aprueba: deja en `datos/sugerencias/guia.json` qué quiere, el borrador entero y si es para ya. Puede sustituir a un encargo anterior.
- **No publica ella.** Lo atienden los agentes de `guia-vibe` (su ADR 14), que lo comprueban, lo escriben, lo examinan y le dicen a Juanjo por Telegram cómo ha quedado. El resultado vuelve en `/para-vera/encargos.json`,
  y Vera lo ve entre sus datos.
- En ese chat no se le ofrecen `apuntar_sugerencia` ni `apuntar_dificultad`.
- Recuerda entero su último mensaje a Juanjo, y lee enteros el mensaje de él y el que cita.
- El fallo de cualquier herramienta queda en el registro: este no estaba, y hubo que deducirlo.

## Alternativas descartadas

- Que `apuntar_sugerencia` funcione también con Juanjo: admite 600 caracteres y ningún enlace, y lo suyo no tiene que pasar por el filtro del grupo.

## Validación

- `pruebas/test_vera.py`: `test_encarga_cambios_de_la_guia_por_orden_de_juanjo`.
- 29-12-2026, en el NAS con el modelo de verdad, en una copia y sin enviar nada (0,55 $): con «publícalo ya» encarga el borrador entero, y con «quita lo de Apps Script», el borrador corregido, las dos veces en lugar de la
  petición del sábado; una pregunta sobre el texto no encarga nada; y lo que falta en una página, sin prisa, queda para el sábado.

## Riesgos

- Que tome por orden algo que no lo es. El cambio se examina igual, y a Juanjo le llega con el número para deshacerlo.
