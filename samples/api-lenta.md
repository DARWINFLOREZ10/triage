# Respuestas lentas en la API de pedidos

Manual ficticio para pruebas.

## Síntomas
El tiempo de respuesta del percentil 95 supera los 3 segundos sin aumento de errores.

## Diagnóstico
1. Comprobar el uso de CPU de las instancias.
2. Revisar las consultas lentas de la base de datos.
3. Comparar el tráfico con el de la semana anterior.

## Acciones
- Si la CPU está saturada sin un despliegue reciente, reiniciar el servicio.
- Si hay una consulta lenta, avisar al equipo de base de datos.
