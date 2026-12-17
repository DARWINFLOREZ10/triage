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

## Pruebas

Necesitan los servicios locales en marcha. Usan una base de datos aparte (`triage_test`).

```bash
cd backend
.venv/bin/pytest
```
