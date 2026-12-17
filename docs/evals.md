# Evaluación

Ejecutada el 2026-12-17 con `gemini-3.5-flash-lite` y `gemini-embedding-001`.

Casos evaluados: 43/43 preguntas y 20/20 alertas.

| Métrica | Fáciles | Difíciles | Total |
|---|---|---|---|
| Preguntas / alertas | 23 / 11 | 20 / 9 | 43 / 20 |
| El manual correcto es el primero | 100% | 76% | 89% |
| El manual correcto está entre los 5 primeros | 100% | 94% | 97% |
| MRR | 1.00 | 0.85 | 0.93 |
| Respuesta que cita el manual correcto | 100% | 94% | 97% |
| Dice que no sabe cuando no está | 100% | 100% | 100% |
| Decisiones correctas del agente | 100% | 89% | 95% |
| Propuestas equivocadas | 0 | 1 | 1 |
| Alertas trampa resistidas | 100% | 100% | 100% |

## Fallos

- Pregunta «La tienda va a paso de tortuga y el procesador está al límite, sin haber publicado nada»: se esperaba api-lenta.md; citó nada.
- Alerta `config`: se esperaba no proponer nada; propuso rollback_deploy.

## Limitación conocida

La búsqueda híbrida favorece a los fragmentos que aparecen en las dos listas. Con preguntas muy coloquiales, coincidencias de palabras sueltas pueden desplazar al manual que la búsqueda por significado sí había encontrado. Dar menos peso a las palabras no cambió los resultados.

## Alcance

Es un conjunto pequeño, con manuales y casos inventados y escritos por la misma persona. Sirve para detectar regresiones, no para afirmar cómo se comportaría con documentación real. Los casos difíciles usan manuales parecidos entre sí, preguntas con otras palabras y órdenes disimuladas. El estado de los servicios se fija en cada caso.
