# Cola de notificaciones móviles retrasada

Manual ficticio para evaluar.

## Síntomas
La cola de notificaciones push crece, pero los workers están activos y consumiendo.

## Diagnóstico
El proveedor externo de notificaciones limita la velocidad de envío. Revisar sus respuestas 429.

## Acciones
No reiniciar los workers: no acelera nada y puede duplicar envíos. Esperar y avisar al equipo móvil.
