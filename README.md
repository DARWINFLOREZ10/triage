# Triage

Asistente de respuesta a incidentes. Recibe una alerta, busca en manuales y casos anteriores, propone una acción citando la fuente y la ejecuta solo después de una aprobación. Las acciones son simuladas.

## Estado

En construcción. Por ahora incluye la base del servidor y los servicios locales.

## Requisitos

- Python 3.14
- Docker, para PostgreSQL y Redis

## Uso local

```bash
cp .env.example .env    # completar los valores
docker compose up -d
```

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload
```

## Pruebas

```bash
cd backend
.venv/bin/pytest
```
