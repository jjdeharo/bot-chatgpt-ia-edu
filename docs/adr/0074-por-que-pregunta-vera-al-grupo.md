# 74. Por qué pregunta Vera al grupo

Fecha: 2026-12-27 · Estado: aceptado; amplía el [71](0071-el-cuaderno-de-vera-lo-que-no-entiende-y-lo-que-aprende.md)

## Contexto

Vera solo preguntaba lo que se sabe por experiencia. Juanjo preguntó si no había más motivos. Se le propusieron cuatro más, y los aprobó
(«sí, añade los cuatro motivos»).

## Decisión

- **La condición común**: pregunta cuando la respuesta la tienen las personas y puede cambiar lo que ella cree o lo que dice la guía. Sigue sin preguntar
  lo que se mira en una página, lo que el grupo ya ha contado ni nada que lleve a dar datos del alumnado, del centro o de su vida.
- **Cada pregunta lleva su motivo** (`cuaderno.MOTIVOS`), que decide cómo se formula (`PREGUNTA_ASI`) y qué se hace con lo que contestan:

| Motivo | Para qué | Cómo se trata |
| --- | --- | --- |
| `desmentir` | Poner a prueba lo que cree: busca a quien le haya pasado lo contrario (la falsación) | Dice lo que cree y pregunta por el caso que lo haría falso. Anota lo que espera y lo compara (ADR 0072) |
| `experiencia` | Cómo lo hacen, si les pasa | Como hasta ahora: no insinúa la respuesta |
| `criterio` | Qué prefieren y por qué, cuando no hay una respuesta correcta | Presenta las opciones con la misma fuerza. No prevé nada ni pone en duda sus fichas |
| `necesidad` | Qué querrían hacer o qué les echa atrás | Sobre algo concreto, no «qué echáis en falta» |
| `fuente` | Las fuentes no lo dicen o se contradicen | Lo que contestan es una pista: vuelve a sus dudas para investigarlo (`Cuaderno.pista`) y no se guarda como ficha |

- **`desmentir` pasa delante** cuando hay varias esperando, salvo que la última también lo fuera, para que las demás no se queden siempre atrás.
- La revisión del sábado (`guia-vibe`) usa los mismos motivos, y al leer lo que contestaron sabe por qué se preguntó.
- El ritmo no cambia: una al día como mucho.

## Alternativas descartadas

- Preguntar para animar el grupo: sería curiosidad fingida, y se nota.
- Una sola instrucción para todas: no insinuar la respuesta y decir lo que cree para que lo desmientan se contradicen.
- Guardar la pista de `fuente` como ficha: parecería algo que ya sabe.

## Validación

- `pruebas/test_vera.py`, `test_pregunta_por_varios_motivos`; en `guia-vibe`, `pruebas/test_puertas.py`.
- 27-12-2026, en el NAS con el modelo de verdad, en una copia y sin publicar: una pregunta de cada motivo, cada una con su forma. Entre 0,10 y 0,17 $ cada una.
- **Falta verlo en el grupo**: que ella misma elija bien el motivo y que la gente conteste.

## Riesgos

- Más motivos son más preguntas. A diario, y al coste medido, serían unos 4 $ al mes, dentro del tope de 25. Si a dos seguidas no contesta nadie, espera cinco días.
- Decir lo que cree puede condicionar a quien contesta: por eso pregunta por el caso contrario, y no si están de acuerdo.
