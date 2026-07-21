"""
Domain-level exceptions. Services/repositories raise these; the global
exception handlers registered in main.py translate them into the standard
JSON error envelope:

    {"success": false, "message": "...", "errors": [...]}
"""
from typing import Any, List, Optional


class AppException(Exception):
    status_code: int = 500

    def __init__(self, message: str = "An unexpected error occurred", errors: Optional[List[Any]] = None):
        self.message = message
        self.errors = errors or []
        super().__init__(message)


class ValidationException(AppException):
    status_code = 422


class UnauthorizedException(AppException):
    status_code = 401

    def __init__(self, message: str = "Not authenticated", errors: Optional[List[Any]] = None):
        super().__init__(message, errors)


class ForbiddenException(AppException):
    status_code = 403

    def __init__(self, message: str = "You do not have access to this resource", errors: Optional[List[Any]] = None):
        super().__init__(message, errors)


class NotFoundException(AppException):
    status_code = 404

    def __init__(self, message: str = "Resource not found", errors: Optional[List[Any]] = None):
        super().__init__(message, errors)


class ConflictException(AppException):
    status_code = 409

    def __init__(self, message: str = "Resource already exists", errors: Optional[List[Any]] = None):
        super().__init__(message, errors)
