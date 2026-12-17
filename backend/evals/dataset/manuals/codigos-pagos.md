# Códigos de error del sistema de pagos

Manual ficticio para evaluar.

- PAY-104: la pasarela no respondió a tiempo. Reintentar el cobro con la misma clave de idempotencia.
- PAY-207: la firma de la respuesta no coincide. Revisar la clave compartida; no reintentar.
- PAY-311: cobro duplicado rechazado. No requiere acción.
