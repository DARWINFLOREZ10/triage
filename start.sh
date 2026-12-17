#!/usr/bin/env bash
# API and worker in one service. If either stops, the container exits and is restarted.
set -euo pipefail

alembic upgrade head

celery -A app.workers.main:celery worker --loglevel=info --pool=solo \
  --without-gossip --without-mingle --without-heartbeat &

# The application reads the proxy headers itself, using TRUSTED_PROXY_HOPS.
uvicorn app.web:create_site --factory --host 0.0.0.0 --port "${PORT:-10000}" --no-proxy-headers &

trap 'kill $(jobs -p) 2>/dev/null' TERM INT
wait -n
exit 1
