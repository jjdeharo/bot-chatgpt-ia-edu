# 83. Vera le cuenta a Juanjo todo lo de la guía

Fecha: 2026-12-30 · Estado: aceptado; completa el [81](0081-vera-encarga-cambios-de-la-guia-por-orden-de-juanjo.md)

## Contexto

Juanjo encargaba los cambios a Vera, pero el resultado le llegaba por otro bot y para deshacerlo tenía que hablar con el Mochuelo. Pidió que todo lo de la guía se centralizara en ella.

## Decisión

- **Vera manda los avisos de los agentes de la guía** (`dar_avisos`): los lee en `/para-vera/avisos`, a cualquier hora y sin gastar en IA, y apunta los dados en `datos/sugerencias/avisos-dichos.json`. Quedan en su memoria del chat, para que Juanjo pueda contestarle sobre ellos.
- **`deshacer_cambio` y `quitar_leccion_agentes`**, solo en el chat privado y por orden suya. Los deja en `datos/sugerencias/ordenes.json`; los cumple `guia-vibe` (su ADR 16) y Vera cuenta cómo ha acabado.
- En la memoria del chat, un aviso va delante de lo último hablado: lo último puede ser el borrador que Juanjo está a punto de aprobar, y es lo único que se guarda entero.

## Alternativas descartadas

- Que Vera redacte cada aviso con IA: cuesta dinero y podría cambiar lo que ha pasado.

## Validación

- `pruebas/test_vera.py`: `test_todo_lo_de_la_guia_pasa_por_ella`.

## Riesgos

- Confundir una lección de su libreta con una de los agentes: tienen números distintos, y los avisos dicen «de los agentes».
