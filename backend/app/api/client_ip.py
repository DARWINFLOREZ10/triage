from fastapi import Request


def client_ip(request: Request) -> str:
    """Dirección del visitante, también detrás de un proxy.

    Cada proxy de confianza añade una entrada al final de X-Forwarded-For. Lo que va antes
    lo puede escribir el propio visitante, así que se cuenta desde la derecha.
    """
    hops = request.app.state.settings.trusted_proxy_hops
    if hops:
        chain = [part.strip() for part in request.headers.get("x-forwarded-for", "").split(",")]
        if len(chain) >= hops and chain[-hops]:
            return chain[-hops]
    return request.client.host if request.client else "unknown"
