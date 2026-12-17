from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def validation_error_handler(request: Request, error: RequestValidationError) -> JSONResponse:
    # La respuesta por defecto repite lo recibido, incluida la contraseña.
    details = [{"loc": item["loc"], "msg": item["msg"]} for item in error.errors()]
    return JSONResponse({"detail": details}, status.HTTP_422_UNPROCESSABLE_CONTENT)
