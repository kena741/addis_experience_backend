from app.core.domain.commons.exceptions import BaseExceptionError


class UserNotFoundError(BaseExceptionError):
    def __init__(self, message: str = "User not found") -> None:
        super().__init__(message=message, status_code=404)


class UserAlreadyExistsError(BaseExceptionError):
    def __init__(self, message: str = "An account with this email or phone already exists") -> None:
        super().__init__(message=message, status_code=409)


class InactiveUserError(BaseExceptionError):
    def __init__(self, message: str = "This account is disabled") -> None:
        super().__init__(message=message, status_code=403)
