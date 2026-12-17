"""Errores de la aplicación; main.py los convierte en respuestas HTTP."""


class AppError(Exception):
    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class BadRequestError(AppError):
    status_code = 400


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class InvalidReferenceError(AppError):
    """El cuerpo referencia un registro que no existe (por ejemplo, un id_libro inválido)."""

    status_code = 422
