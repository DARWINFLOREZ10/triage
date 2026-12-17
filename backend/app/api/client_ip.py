from fastapi import Request


def client_ip(request: Request) -> str:
    """Visitor address, also behind a proxy.

    Each trusted proxy appends one entry to X-Forwarded-For. Anything before that can be
    written by the visitor, so entries are counted from the right.
    """
    hops = request.app.state.settings.trusted_proxy_hops
    if hops:
        chain = [part.strip() for part in request.headers.get("x-forwarded-for", "").split(",")]
        if len(chain) >= hops and chain[-hops]:
            return chain[-hops]
    return request.client.host if request.client else "unknown"
