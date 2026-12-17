# Triage

Asistente de respuesta a incidentes. Recibe una alerta, busca en manuales y casos anteriores, propone una acción citando la fuente y la ejecuta solo después de una aprobación. Las acciones son simuladas.

## Estado

En construcción. Incluye usuarios con roles (administrador y operador), inicio de sesión y carga de documentos (PDF, DOCX, TXT y Markdown, hasta 5 MB) procesados en segundo plano, y preguntas sobre esos documentos con búsqueda híbrida (significado y palabras), respuesta por partes y citas verificadas.

## Requisitos

- Python 3.14
- Docker, para PostgreSQL y Redis

## Uso local

```bash
cp .env.example .env    # completar los valores
docker compose up -d    # PostgreSQL en 5433 y Redis en 6380
```

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
.venv/bin/python -m app.cli.create_admin
.venv/bin/uvicorn app.main:create_app --factory --reload
```

Para ver la documentación de la API en `/docs`, usar `APP_ENV=development`.

El procesamiento de documentos corre en otra terminal y necesita `GEMINI_API_KEY`:

```bash
cd backend
.venv/bin/celery -A app.workers.main:celery worker --loglevel=info --concurrency=2
```

Los manuales de `samples/` son ficticios y sirven para probar. En el plan gratuito de Gemini, Google puede usar lo que se envía: no subir documentos reales.

Las preguntas se envían a `POST /conversations/ask`. La respuesta llega como Server-Sent Events: varios `token` y un `done` con las fuentes.

## Alertas

Otros sistemas envían alertas a `POST /webhooks/alerts` con dos encabezados:

- `X-Timestamp`: hora actual en segundos (Unix).
- `X-Signature`: HMAC-SHA256 en hexadecimal de `timestamp.cuerpo`, con `ALERT_WEBHOOK_SECRET`.

Se rechazan firmas con más de 5 minutos. Repetir el mismo par `source` y `external_id` no crea otra alerta.

Para enviar una alerta de prueba con el servidor en marcha:

```bash
cd backend
.venv/bin/python -m app.cli.send_test_alert
```

## Agente

Cada alerta nueva se investiga en segundo plano (hace falta el worker). El agente consulta los manuales, el estado del servicio y las alertas anteriores, y termina proponiendo una acción o indicando que no hay una respaldada. No ejecuta nada.

- Las acciones salen de una lista cerrada y siempre apuntan al servicio de la alerta.
- Sin una cita de un manual no hay propuesta.
- Máximo 6 pasos por investigación y 50 investigaciones al día.
- El estado del servicio es simulado.

El recorrido completo se consulta en `GET /alerts/{id}/investigations`.

## Aprobación y ejecución

Una propuesta se aprueba o rechaza en `POST /investigations/{id}/approve` y `/reject`.

- Caduca a los 30 minutos.
- Volver de versión y ampliar disco requieren un administrador.
- Queda registrado quién decidió, cuándo y con qué comentario.
- Se ejecuta como máximo una vez. Si el proceso muere a mitad, la acción queda en `executing` para revisarla a mano: es preferible a repetirla.
- La ejecución es simulada; no se toca ningún servidor.

## Interfaz

Con la API y el worker en marcha:

```bash
cd frontend
npm install
npm run dev
```

Abre http://localhost:5173. Las peticiones a `/api` se reenvían al puerto 8000, así el navegador ve un solo origen y el servidor no necesita CORS. `npm test` ejecuta las pruebas y `npm run build` genera los archivos estáticos.

## Demo para visitantes

Con `DEMO_MODE=true`, cualquiera puede entrar sin cuenta (`POST /auth/guest`) y simular un incidente (`POST /demo/incidents`) para seguir el flujo completo.

Un invitado puede preguntar, ver alertas y manuales, y decidir sobre los incidentes que genera la demo. No puede subir documentos, crear usuarios, enviar alertas propias ni aprobar acciones reservadas a administradores. Cada visitante recibe un usuario temporal y hay límites por visitante y por día.

Lo que un visitante escribe en el chat se envía a Gemini.

## Evaluación

Mide la búsqueda, las respuestas y las decisiones del agente con casos inventados. Usa una base aparte (`triage_eval`) y llama a Gemini, con pausas para respetar la capa gratuita.

```bash
cd backend
.venv/bin/python -m evals.run            # continúa donde quedó
.venv/bin/python -m evals.run --fresh    # repite todo
```

Últimos resultados en [docs/evals.md](docs/evals.md).

## Pruebas

Necesitan los servicios locales en marcha. Usan una base de datos aparte (`triage_test`).

```bash
cd backend
.venv/bin/pytest
```
