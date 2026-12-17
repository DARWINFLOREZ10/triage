from fastapi import Request, status
from fastapi.responses import JSONResponse

# Room for the headers of the upload form itself.
MULTIPART_OVERHEAD = 16 * 1024
MAX_BODY_BYTES = 16 * 1024


async def limit_body_size(request: Request, call_next):
    """Rejects large bodies before reading them."""
    if request.method in ("POST", "PUT", "PATCH"):
        length = request.headers.get("content-length")
        # Without a declared length the size of a chunked upload is unknown.
        if "transfer-encoding" in request.headers or (length and not length.isdecimal()):
            return JSONResponse({"detail": "Content-Length is required"}, status.HTTP_411_LENGTH_REQUIRED)
        limit = MAX_BODY_BYTES
        # When mounted under a prefix, the path arrives with it in front.
        path = request.url.path.removeprefix(request.scope.get("root_path", ""))
        if path == "/documents":
            limit = request.app.state.settings.max_upload_bytes + MULTIPART_OVERHEAD
        if int(length or 0) > limit:
            return JSONResponse(
                {"detail": "The request is too large"}, status.HTTP_413_CONTENT_TOO_LARGE
            )
    return await call_next(request)
