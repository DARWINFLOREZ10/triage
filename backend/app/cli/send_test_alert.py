import json
from time import time
from urllib import error, request

from app.core.config import get_settings
from app.core.signatures import sign

URL = "http://127.0.0.1:8000/webhooks/alerts"

ALERT = {
    "source": "monitor-demo",
    "external_id": "email-queue-001",
    "title": "Email queue is over 1,000 tasks",
    "description": "The queue has been growing for 10 minutes.",
    "severity": "high",
    "service": "email-worker",
}


def main(url: str = URL) -> None:
    secret = get_settings().alert_webhook_secret.get_secret_value()
    if len(secret) < 32:
        raise SystemExit("ALERT_WEBHOOK_SECRET is missing in .env (at least 32 characters).")

    body = json.dumps(ALERT).encode()
    timestamp = str(int(time()))
    headers = {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Signature": sign(secret, timestamp, body),
    }
    try:
        with request.urlopen(request.Request(url, body, headers), timeout=10) as response:
            print(response.status, "new" if response.status == 202 else "already existed")
    except error.HTTPError as failure:
        raise SystemExit(f"The server answered {failure.code}")
    except error.URLError:
        raise SystemExit("Cannot reach the server. Is it running?")


if __name__ == "__main__":
    main()
