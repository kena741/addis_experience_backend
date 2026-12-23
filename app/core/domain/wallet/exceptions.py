from app.core.domain.commons.exceptions import BaseExceptionError


class InsufficientBalanceError(BaseExceptionError):
    def __init__(self, message: str = "Insufficient wallet balance") -> None:
        super().__init__(message=message, status_code=402)
