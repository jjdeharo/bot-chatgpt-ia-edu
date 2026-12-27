# 71. El cuaderno de Vera: lo que no entiende y lo que aprende

Fecha: 2026-12-26 · Estado: aceptado; lo que pasa cuando algo contradice una ficha, en el ADR 0072; el archivo, la búsqueda por significado y las fichas generales, en el 0073

## Contexto

Vera preguntaba al grupo las dudas de la revisión del sábado (ADR 12 de `guia-vibe`), pero si al contestar sabía el qué y no el porqué, no quedaba
en ninguna parte. Juanjo: «quiero que sea una curiosidad semejante a la humana, eso es lo que hace que un agente inteligente además sea
experto». Preguntó también si lo que apuntan los agentes puede crecer hasta dejar de ser útil, y si podrían leer poco y buscar el resto. Aprobó el
cuaderno con un matiz: «quiero que pregunte en el grupo porque quiero que quede patente su curiosidad».

## Decisión

`scripts/cuaderno.py` (sin IA) guarda `datos/sugerencias/cuaderno.json`, y `vera.py` lo usa.

- **Dudas.** Vera apunta lo que no sabe, o no sabe por qué es así, al contestar (`apuntar_duda`, dos por consulta), al leer la guía el sábado
  (`porques.json`) o al investigar otra cosa. Juanjo se las puede encargar por privado. Solo de su oficio.
- **Una investigación al día como mucho**, desde las 9 h, con Sonnet 5.6 y hasta tres búsquedas y tres páginas: el cuaderno, la guía y el grupo; después, internet. El encargo le pide que intente
  demostrar que su explicación es falsa. Dos intentos y la deja. Si no hay dudas, vuelve a comprobar una ficha vieja.
- **Fichas.** Título, explicación, fuentes, fecha y seguridad: `comprobado`, `experiencia` (lo que contó el grupo) o `suposicion`. Un programa
  quita las fuentes que no ha leído, y sin fuente nada queda como comprobado.
- **Presupuesto propio: 6 $ al mes** (`TOPE_CURIOSIDAD`), dentro del tope general de 25. Se reparte por días, así que una investigación cara retrasa la
  siguiente: sale más o menos una cada dos días.
- **Pregunta en el grupo** lo que intriga y se sabe por experiencia (desde el ADR 0074, también por otros cuatro motivos), una al día como mucho (desde el 27-12-2026, a petición de Juanjo: «de momento cada dia»; antes, un día sí y otro no), **también si ese día ya ha contestado a alguien**:
  antes solo lo hacía los días en que no escribía, y en un grupo activo casi no se la vería preguntar. Si a las dos últimas no contestó nadie, espera
  cinco días. Se turnan las del cuaderno y las del sábado. A quien le contesta le puede hacer una repregunta corta, una sola.
- **Lee poco y busca el resto.** Con cada mensaje solo lee los 40 títulos más usados; lo demás, con `buscar_cuaderno`.
- **Topes**: 30 dudas, que caducan a los 60 días, y 250 fichas. Sale antes lo menos usado, nunca lo del último mes. Una ficha que repite otra la sustituye.
- **La libreta de lecciones**, que lee entera, tiene un tope de 500 palabras. Al pasarlo, Sonnet junta las que tratan de lo mismo; un programa
  comprueba que no falte ninguna, archiva las de antes y se lo dice a Juanjo.
- Juanjo lo ve con `/cuaderno`.

## Alternativas descartadas

- Leer siempre el cuaderno entero: cuesta más en cada mensaje y tapa lo importante.
- Investigar con Opus: 0,47 y 0,82 $ en las dos que se probaron, de 14 a 25 $ al mes a una por día.
- Investigar en el momento de contestar: haría esperar a la persona.
- Curiosidad por cualquier tema: gastaría sin mejorar lo que sabe hacer.

## Validación

- `pruebas/test_vera.py`: una duda al día y por interés, los dos intentos, las fuentes no leídas, los topes con 300 fichas, el presupuesto y la libreta.
- 26-12-2026, en el NAS con los modelos de verdad y sin publicar nada. Con Sonnet, por qué la IA estropea lo que funcionaba en una conversación larga
  (0,50 $: tres causas, con dos estudios y lo que no se sabe) y por qué la voz del navegador falla en algunas tabletas (0,18 $: solo encontró
  una página de 2019 y lo dejó como suposición). De la primera salió una pregunta para el grupo, 0,10 $.
- Una libreta inventada de 7 lecciones y 570 palabras quedó en 6 y 121, con todas las indicaciones.
- Falta verlo en el grupo.

## Riesgos

- Puede guardar una explicación falsa que parezca buena. Lo limitan las fuentes, la seguridad escrita y la vuelta a comprobar (120 días lo comprobado,
  45 las suposiciones). Para llegar a la guía, además, pasa el examen de siempre.
- Lo que lee en internet puede intentar engañarla: solo guarda texto sin enlaces ni usuarios, que después lee como datos.
- Puede cansar al grupo. Por eso espera más si no le contestan, y Juanjo la puede corregir por privado.
