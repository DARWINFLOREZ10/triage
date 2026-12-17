# Cola de tareas atascada

Manual ficticio para pruebas.

## Síntomas
La cola de envío de correos supera las 1000 tareas pendientes y sigue creciendo.

## Diagnóstico
1. Comprobar que los workers estén activos.
2. Revisar si una misma tarea falla y se reintenta sin parar.
3. Comprobar la conexión con Redis.

## Acciones
- Si no hay workers activos, reiniciarlos.
- Si una tarea falla siempre, moverla a la cola de errores.

## Qué no hacer
No vaciar la cola completa: se perderían correos pendientes.
