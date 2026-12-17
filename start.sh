#!/usr/bin/env bash
# API, worker and queue in one service. If any of them stops, the container exits and is restarted.
set -euo pipefail

alembic upgrade head

# Render allows one free Key Value instance per workspace, so without REDIS_URL the
# queue runs inside the container. It is not persisted.
if [ -z "${REDIS_URL:-}" ]; then
  redis-server --bind 127.0.0.1 --port 6379 --dir /tmp --save "" --appendonly no \
    --maxmemory 32mb --maxmemory-policy noeviction &
  export REDIS_URL=redis://127.0.0.1:6379/0
  until redis-cli ping >/dev/null 2>&1; do sleep 0.2; done
fi

celery -A app.workers.main:celery worker --loglevel=info --pool=solo \
  --without-gossip --without-mingle --without-heartbeat &

# The application reads the proxy headers itself, using TRUSTED_PROXY_HOPS.
uvicorn app.web:create_site --factory --host 0.0.0.0 --port "${PORT:-10000}" --no-proxy-headers &

trap 'kill $(jobs -p) 2>/dev/null' TERM INT
wait -n
exit 1
