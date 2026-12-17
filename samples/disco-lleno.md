# Disco casi lleno en la base de datos

Manual ficticio para pruebas.

## Síntomas
El uso de disco del servidor de base de datos supera el 90 %.

## Diagnóstico
1. Identificar las tablas que más crecieron en la última semana.
2. Revisar el tamaño de los registros y de los archivos temporales.

## Acciones
- Rotar y comprimir los registros antiguos.
- Ampliar el volumen si el crecimiento es legítimo.

## Qué no hacer
No borrar filas ni archivos de datos a mano.
