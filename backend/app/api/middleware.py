from fastapi import Request, status
from fastapi.responses import JSONResponse

# Margen para los encabezados propios del formulario de subida.
MULTIPART_OVERHEAD = 16 * 1024
MAX_BODY_BYTES = 16 * 1024


async def limit_body_size(request: Request, call_next):
    """Rechaza cuerpos grandes antes de leerlos."""
    if request.method in ("POST", "PUT", "PATCH"):
        length = request.headers.get("content-length")
        # Sin longitud declarada no se puede saber el tamaño de un envío por partes.
        if "transfer-encoding" in request.headers or (length and not length.isdecimal()):
            return JSONResponse({"detail": "Falta Content-Length"}, status.HTTP_411_LENGTH_REQUIRED)
        limit = MAX_BODY_BYTES
        # Publicada bajo un prefijo, la ruta llega con él por delante.
        path = request.url.path.removeprefix(request.scope.get("root_path", ""))
        if path == "/documents":
            limit = request.app.state.settings.max_upload_bytes + MULTIPART_OVERHEAD
        if int(length or 0) > limit:
            return JSONResponse(
                {"detail": "La petición es demasiado grande"}, status.HTTP_413_CONTENT_TOO_LARGE
            )
    return await call_next(request)
