# 56. La búsqueda por palabras, por raíz y con nombres parecidos

Fecha: 2026-11-29 · Estado: aceptado

## Contexto

Los bots buscan en los mensajes y en la biblioteca de cada grupo por significado y por palabras, y funden los dos
órdenes (ADR 0001). La parte de palabras buscaba cada palabra de la pregunta tal cual, sin tildes. «Aplicación» no
encontraba «aplicaciones», un nombre mal escrito no encontraba nada, y entraban en la búsqueda todas las palabras de
más de dos letras, también «quién», «para» o «alguien». El buscador de los agentes del Diario de IA Educativa (su
ADR 0061) ya comparaba raíces, quitaba las palabras vacías y probaba con los nombres parecidos. Juanjo preguntó el
29-11-2026 si los bots podían buscar por palabras como los agentes, y lo pidió tras saber la diferencia: «Hazlo,
quiero que los bots funcionen bien».

## Decisión

- **El índice guarda también las raíces** (`indexar.py`): en `palabras.db`, junto a las tablas de siempre, una
  tabla FTS5 con las raíces de cada texto (`mensajes_raices`, `biblioteca_raices`) y el vocabulario de cada
  colección (raíz, palabra y sus dos primeras letras). Las raíces son las del algoritmo Snowball del castellano de
  `py_rust_stemmers`, que ya viene con fastembed: no hay dependencia nueva.
- **La consulta** (`buscador.py`): las raíces de las palabras de la pregunta, sin las vacías (la lista del diario
  más «quién», «alguien», «grupo» y «vez»). De una palabra que no sale en ningún texto, las raíces de hasta tres
  parecidas que empiezan igual (`difflib`, 0,8): «Vilella» encuentra «Vilela».
- **Un índice anterior sigue sirviendo**: el buscador mira si están las tablas nuevas y, si no, busca como antes.
  `indexar.py` rehace un índice sin raíces aunque no haya nada nuevo, reutilizando todos los vectores (unos 11
  segundos para los tres grupos en el NAS).
- **Lo demás no cambia**: la fusión con el buscador de significados y los filtros de autor y fechas.
- **El Repositorio de VCE y la hemeroteca siguen como estaban** (con `consulta_fts`): medido con ellos, no compensa
  (ver «Cómo se validó»). La documentación de eXeLearning sí lo lleva desde el ADR 0058: la medida de aquí, con el
  título de cada apartado como pregunta, no servía para ella. Las tablas de raíces se crean y se
  consultan con `buscador.crear_raices()` y `buscador.buscar_raices()`, que servirían también para ellos.

## Alternativas descartadas

- **Dejarlo como estaba**, porque el de significados ya compensa las formas de las palabras: lo compensa con lo bien
  escrito, no con un nombre mal escrito (ver «Cómo se validó»).
- **Instalar `snowballstemmer`**, como el diario: el mismo algoritmo ya está en el contenedor.

## Consecuencias

- `palabras.db` pasa de 16 a 33 MB en ChatGPT-IA-edu.
- La parte de palabras de una búsqueda tarda menos (mediana de 43 ms frente a 73, con menos palabras), y la búsqueda
  entera, lo mismo (unos 380 ms, casi todo el viaje al servicio de significado).
- Las raíces son las del castellano: en catalán y gallego encuentra la palabra exacta y algunas variantes.

## Cómo se validó

Con el buscador real del bot, en el NAS, sobre una copia del índice rehecha con el código nuevo (29-11-2026). Cuenta
el puesto del mensaje correcto en la búsqueda entera (significado y palabras juntos):

| Conjunto | Entre los 5 primeros: antes → ahora | Puesto mediano | Sube / baja |
|---|---|---|---|
| 18 preguntas de prueba reales (`datos/preguntas-prueba.json`) | 9 → 9 | 4 → 5 | 8 / 4 |
| 107 artículos del diario y el mensaje del que salieron | 84 → 83 | 1 → 1 | 15 / 13 |
| Las preguntas de prueba con una letra de menos en un nombre | 5 → 6 de 12 | 17,5 → 7,5 | 6 / 1 |
| Los artículos con una letra de menos en un nombre | 67 → 70 de 87 | 1 → 1 | 13 / 11 |

Con lo bien escrito queda casi igual; con un nombre mal escrito, mejor. Las pruebas sin red
(`pruebas/test_palabras_raices.py`) comprueban las raíces, los nombres parecidos, las palabras vacías, el filtro de
permitidos y que un índice anterior busca como antes.

**Los otros tres buscadores**, medidos el 29-11-2026 en el NAS con sus datos y su buscador de significados (lo
correcto, el primero: antes → con raíces; sube / baja):

| Buscador y prueba | El primero | Sube / baja |
|---|---|---|
| Hemeroteca: el mensaje del grupo busca su pieza (187) | 167 → 164 | 10 / 14 |
| Hemeroteca, con una letra de menos (187) | 165 → 164 | 12 / 15 |
| Repositorio: el titular del artículo del diario busca la ficha (18) | 18 → 18 | 0 / 0 |
| Documentación de eXeLearning: el título de un apartado busca el apartado (150) | 122 → 118 | 3 / 10 |
| Documentación, con una letra de menos (138) | 101 → 109 | 21 / 14 |

En la hemeroteca no mejora y en el Repositorio ya acertaba siempre: no se aplica, y se vuelve a medir si cambian sus
textos o el modo de buscar. La prueba de la documentación (el título de un apartado busca su apartado) resultó no
valer: el título repite las palabras del apartado. Con preguntas de docentes contadas con otras palabras, sí
compensa, con menos peso para las palabras (ADR 0058).
