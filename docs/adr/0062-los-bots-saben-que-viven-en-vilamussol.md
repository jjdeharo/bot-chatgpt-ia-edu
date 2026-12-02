# 62. Los bots saben que viven en Vilamussol

Fecha: 2026-12-02 · Estado: aceptado

## Contexto

Vilamussol es el pueblo dibujado donde se ve en directo trabajar a los agentes de IA de Juanjo
(`automatizaciones/vilamussol`, versión pública en https://bilateria.org/vilamussol/). Karla vive en el Taller de
eXeLearning y el Bot de IA Educativa, en la Oficina de información. Pero ellos no lo sabían: a «¿dónde vives?»,
Karla contestó que en Telegram y en los servidores de Anthropic, y terminó con una marca que se había inventado,
«[[sin sentido]]», que llegó tal cual a la persona. Juanjo: «habría que darle la información de Vilamussol con la
url para que la proporcione cuando convenga»; y del Bot de IA Educativa, «pasará lo mismo».

## Decisión

1. **Cada bot sabe cuál es su casa y quiénes son sus vecinos**, en sus instrucciones («Sobre ti» de Karla, en
   `karla.py`; el final de `SISTEMA` en `consultar.py`), y que allí se le ve atender cada consulta sin que se sepa qué
   le preguntan. Si le preguntan dónde vive, quiénes son sus vecinos o cómo se le ve trabajar, lo cuenta y da el
   enlace. Lo de Telegram y los servidores sigue igual: es dónde funciona, y Vilamussol, dónde se le ve.
2. **El enlace es `https://bilateria.org/vilamussol/index.html`**, no la dirección de la carpeta: Telegram guardó
   esa sin vista previa y no la suelta (ADR 0006 de Vilamussol).
3. **Una marca final que el modelo se invente no llega a la persona** (`MARCA_INVENTADA` en `consultar.py`): una
   última línea con solo `[[palabras]]`, sin enlace, se quita como las tres marcas de siempre, pero no cuenta como
   ninguna de ellas. Las fuentes llevan enlace (con `/`, `:` o `.`), así que no se tocan.

## Validación

`pruebas/test_memoria_programa.py`: la respuesta de Karla con «[[sin sentido]]» sale sin la marca y sin contar como
pregunta sin resolver; una fuente con enlace se queda; las instrucciones de los dos bots llevan su casa y el enlace.
Las 305 pruebas, limpias. Falta verlo en Telegram con una pregunta de verdad, ya desplegado.
