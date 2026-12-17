# Triage

Asistente de respuesta a incidentes. Recibe una alerta, busca en manuales y casos anteriores, propone una acción citando la fuente y la ejecuta solo después de una aprobación. Las acciones son simuladas.

## Estado

En construcción. Incluye usuarios con roles (administrador y operador), inicio de sesión y servicios locales.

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

## Pruebas

Necesitan los servicios locales en marcha. Usan una base de datos aparte (`triage_test`).

```bash
cd backend
.venv/bin/pytest
```
