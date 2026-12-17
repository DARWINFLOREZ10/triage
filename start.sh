#!/usr/bin/env bash
# Servidor y worker en un mismo servicio. Si uno cae, el contenedor termina y se reinicia.
set -euo pipefail

alembic upgrade head

celery -A app.workers.main:celery worker --loglevel=info --pool=solo \
  --without-gossip --without-mingle --without-heartbeat &

# Las cabeceras de proxy las interpreta la aplicación según TRUSTED_PROXY_HOPS.
uvicorn app.web:create_site --factory --host 0.0.0.0 --port "${PORT:-10000}" --no-proxy-headers &

trap 'kill $(jobs -p) 2>/dev/null' TERM INT
wait -n
exit 1
