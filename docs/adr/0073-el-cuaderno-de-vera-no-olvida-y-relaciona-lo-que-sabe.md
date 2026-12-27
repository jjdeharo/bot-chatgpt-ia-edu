# 73. El cuaderno de Vera no olvida y relaciona lo que sabe

Fecha: 2026-12-27 · Estado: aceptado

## Contexto

Juanjo preguntó si lo que Vera va aprendiendo puede saturar su contexto, o si tiene un sistema parecido al de la memoria expandida. Lo tenía a
medias (ADR 0071): lee solo 40 títulos y busca el resto. Pero al pasar de 250 fichas borraba las menos usadas, buscaba solo por palabras
(«lectura en alto» no encontraba la ficha de la voz) y nunca relacionaba lo que sabía. Pidió arreglar las tres cosas.

## Decisión

- **Un archivo.** Lo que no cabe pasa a `cuaderno-archivo.json`. `buscar_cuaderno` mira también allí, y la ficha que encuentra vuelve al cuaderno.
  La que se corrige se archiva como `sustituida`: queda guardada, pero no se busca en ella, porque ya no es lo que cree.
- **Por significado y por palabras**, sumando los dos puestos como en el buscador del grupo. Los vectores los da `bot-significado`, el servicio que
  ya había (ADR 0012), sin gasto de API, y se guardan en `cuaderno-vectores.npz`. Si no responde, busca solo por palabras.
- **Fichas generales.** Una vez por semana, un programa busca de tres a seis fichas que se parezcan y Sonnet mira si hay una causa común que además
  sirva para prever otros casos. Lo normal es que no, y entonces no guarda nada ni vuelve a mirar ese grupo.
    - La general entra en el índice en lugar de las que reúne, que siguen en el cuaderno y salen al buscar: sabe más leyendo lo mismo.
    - **Nace como suposición**, porque la ha deducido ella, y con el caso que la haría falsa. Investigarlo pasa a ser una de sus dudas.
    - Si una de las que reúne cambia o queda en duda, toca volver a comprobar la general.
- Todo sale de los 6 $ al mes de la curiosidad. `/cuaderno` enseña las generales y cuántas hay en el archivo.

## Alternativas descartadas

- Subir el tope de 250 fichas: retrasa el problema.
- Juntar las fichas y quitar las de origen: se perderían detalles y fuentes, y un error al juntarlas no se podría deshacer.
- Dar por comprobada la general si lo están las suyas: que cada caso sea cierto no prueba la causa común.
- Que Vera decida cuándo relacionar mientras contesta: haría esperar a la persona.

## Validación

- `pruebas/test_vera.py`: lo archivado vuelve, no sobra ni falta ninguna ficha, lo que ya no cree no reaparece, la caída del servicio y las generales
  (una por semana, corregirlas no quita las suyas, no se repite un grupo).
- 27-12-2026, en el NAS, con los modelos de verdad y en una copia: tres fichas suyas y diez inventadas. Las consultas sin relación («receta de tortilla»)
  se quedan en 0,27 o menos y las que sí la tienen pasan de 0,28; entre fichas del mismo tema hay de 0,49 a 0,78. De ahí, los umbrales 0,28 y 0,47.
- Relacionar: de tres fichas sobre avances perdidos sacó la causa común (lo guardado vive en un navegador y dura lo que este permita), con lo que
  permite prever y su caso en contra. Con tres sobre la voz en tabletas, de causas distintas, contestó que nada en común. Las tres
  llamadas, 0,02 $.

## Riesgos

- Los umbrales salen de trece fichas. Con el cuaderno lleno puede haber que ajustarlos; si se queda corto, se pierde una relación, no una ficha.
- Una explicación general falsa parece más convincente que una ficha suelta. Por eso nace como suposición y con el encargo de desmentirla.
- **Falta verlo con su cuaderno**: hoy tiene tres fichas, de temas distintos.
