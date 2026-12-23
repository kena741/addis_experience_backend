class BaseExceptionError(Exception):
    def __init__(self, *, message: str, status_code: int) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class NotFoundError(BaseExceptionError):
    def __init__(self, message: str = "Not found") -> None:
        super().__init__(message=message, status_code=404)


class ConflictError(BaseExceptionError):
    def __init__(self, message: str = "Conflict") -> None:
        super().__init__(message=message, status_code=409)


class ValidationError(BaseExceptionError):
    def __init__(self, message: str = "Invalid request") -> None:
        super().__init__(message=message, status_code=400)


class ForbiddenError(BaseExceptionError):
    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message=message, status_code=403)
