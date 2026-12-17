import json
from time import time
from urllib import error, request

from app.core.config import get_settings
from app.core.signatures import sign

URL = "http://127.0.0.1:8000/webhooks/alerts"

ALERT = {
    "source": "monitor-demo",
    "external_id": "cola-correos-001",
    "title": "La cola de correos supera las 1000 tareas",
    "description": "La cola sigue creciendo desde hace 10 minutos.",
    "severity": "high",
    "service": "correo-worker",
}


def main(url: str = URL) -> None:
    secret = get_settings().alert_webhook_secret.get_secret_value()
    if len(secret) < 32:
        raise SystemExit("Falta ALERT_WEBHOOK_SECRET en .env (mínimo 32 caracteres).")

    body = json.dumps(ALERT).encode()
    timestamp = str(int(time()))
    headers = {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Signature": sign(secret, timestamp, body),
    }
    try:
        with request.urlopen(request.Request(url, body, headers), timeout=10) as response:
            print(response.status, "nueva" if response.status == 202 else "ya existía")
    except error.HTTPError as failure:
        raise SystemExit(f"El servidor respondió {failure.code}")
    except error.URLError:
        raise SystemExit("No hay conexión con el servidor. ¿Está en marcha?")


if __name__ == "__main__":
    main()
