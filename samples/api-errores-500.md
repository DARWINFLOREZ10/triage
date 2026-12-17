# Aumento de errores 500 en la API de pagos

Manual ficticio para pruebas.

## Síntomas
La tasa de respuestas 500 supera el 5 % durante más de cinco minutos.

## Diagnóstico
1. Revisar si hubo un despliegue en los últimos 30 minutos.
2. Revisar el uso del pool de conexiones a la base de datos.
3. Buscar en los registros la excepción más repetida.

## Acciones
- Si coincide con un despliegue, volver a la versión anterior.
- Si el pool está agotado, reiniciar el servicio de la API.

## Aprobación
Volver a una versión anterior requiere aprobación de un administrador.
