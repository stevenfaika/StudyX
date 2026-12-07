"""Single source of truth for the global error envelope factory."""
from __future__ import annotations

from fastapi import HTTPException, status


class AppError(HTTPException):
    """Raised from services to generate the standard error envelope."""

    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.error_code = error_code


def not_found(resource: str, error_code: str | None = None) -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, f"{resource} not found", error_code=error_code)


def conflict(detail: str, error_code: str | None = None) -> AppError:
    return AppError(status.HTTP_409_CONFLICT, detail, error_code=error_code)


def bad_request(detail: str, error_code: str | None = None) -> AppError:
    return AppError(status.HTTP_400_BAD_REQUEST, detail, error_code=error_code)


def unauthorized(detail: str, error_code: str | None = None) -> AppError:
    return AppError(status.HTTP_401_UNAUTHORIZED, detail, error_code=error_code, headers={"WWW-Authenticate": "Bearer"})


def forbidden(detail: str = "Not allowed", error_code: str | None = None) -> AppError:
    return AppError(status.HTTP_403_FORBIDDEN, detail, error_code=error_code)


def internal(detail: str = "Internal server error", error_code: str | None = None) -> AppError:
    return AppError(status.HTTP_500_INTERNAL_SERVER_ERROR, detail, error_code=error_code)
