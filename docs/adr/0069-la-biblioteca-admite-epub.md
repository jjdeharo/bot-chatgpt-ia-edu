# 69. La Biblioteca digital admite EPUB

Fecha: 2026-12-22 · Estado: aceptado

## Contexto

Juanjo pidió que la Sala de lectura abriese también EPUB (ADR 17 de la Sala). El bot, que es por donde llegan los documentos, solo
admitía PDF, y todo el recorrido lo daba por hecho: la recepción, el índice, la ficha de la web y la publicación.

## Decisión

- **Un solo sitio lee los documentos**, `scripts/libros.py`: dice si es un PDF o un EPUB por su contenido y da su texto y sus metadatos.
  Un EPUB se lee con la biblioteca de serie de Python; no hace falta otra imagen de Docker.
- **Las páginas de un EPUB** se cuentan de 1.800 en 1.800 letras, como en la Sala, para leer de él lo mismo que de un PDF.
- **La web sabe que es un EPUB por el nombre** del campo `archivo`, que acaba en `.epub`; en el almacén va como `<id>.epub`.
- **Con protección anticopia no se admite**: no se puede leer, ni aquí ni en la Sala. Se rechaza como un PDF escaneado, con la
  posibilidad de siempre de pedir una revisión.
- **Tope a lo que se descomprime** (10 MB por capítulo y 60 en total), porque el archivo viene de fuera.

## Lo que queda fuera

Un enlace a un EPUB: por enlace, el bot sigue buscando el PDF (ADR 35). El EPUB se manda como archivo.

## Validación

`pruebas/test_libros.py`, y la publicación entera con repositorios de prueba: el EPUB llega al almacén, a su catálogo y a la web, y se
quita de los tres sitios.
