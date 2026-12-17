from fastapi import Request, status
from fastapi.responses import JSONResponse

# Margen para los encabezados propios del formulario de subida.
MULTIPART_OVERHEAD = 16 * 1024


async def limit_upload_size(request: Request, call_next):
    """Rechaza archivos grandes antes de leer el cuerpo de la petición."""
    if request.method == "POST" and request.url.path == "/documents":
        length = request.headers.get("content-length", "")
        if not length.isdigit():
            return JSONResponse({"detail": "Falta Content-Length"}, status.HTTP_411_LENGTH_REQUIRED)
        limit = request.app.state.settings.max_upload_bytes + MULTIPART_OVERHEAD
        if int(length) > limit:
            return JSONResponse(
                {"detail": "El archivo es demasiado grande"}, status.HTTP_413_CONTENT_TOO_LARGE
            )
    return await call_next(request)
