# 57. Buscar a una persona con el nombre mal escrito

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

Para responder qué ha dicho alguien, los bots buscan primero a la persona con la herramienta `buscar_autor`
(`Consulta.autores()` y `Buscador.autores()`), que solo encontraba un nombre contenido tal cual en el de la persona,
sin tildes, o su @usuario exacto: «Raul Tores» no encontraba a Raül Torres. Salió en la revisión de los buscadores del
29-11-2026, y Juanjo aprobó arreglarlo ese día.

## Decisión

- **Primero, como antes**: el nombre contenido en el de la persona o el @usuario exacto, en todos los grupos.
- **Solo si no sale nadie, los parecidos**: las personas cuyo nombre, un tramo de su nombre de tantas palabras como lo
  buscado («Tores» frente a «Torres» en «Raül Torres») o su @usuario se parecen al menos un 0,8 (`difflib`,
  `buscador.parecido()`). Cada nombre distinto se compara una sola vez.
- **Marcadas como aproximadas**: llevan «aproximado», para que el bot confirme que es la persona antes de atribuirle
  nada (ADR 0066 del diario: quién es quién, por la cuenta y no por el nombre).

## Alternativas descartadas

- **Parecidos siempre, junto a los exactos**: con un nombre bien escrito añadiría personas que no se buscaban.

## Cómo se validó

En el NAS, con los tres grupos, el 29-11-2026: «Raul Tores» da Raül Torres, «Sandra Fortaneta» da Sandra Fortanet,
«Merce Feo» da Mercè Feu, «Felip Saroca» da Felip Sarroca i Gil y «Magda Dias» da Magda Diaz-G, todos como
aproximados y en unos 0,35 segundos; «Raül Torres» sale como antes, sin marca, y «Zacarias Pitufo» no da nadie. Las
pruebas sin red están en `pruebas/test_autores_parecidos.py`.
