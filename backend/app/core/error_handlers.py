"""
Centralized Error Handling for ALPR System
Custom exception handlers and error responses
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from loguru import logger
import traceback


class ALPRException(Exception):
    """Base exception for ALPR system"""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class DatabaseError(ALPRException):
    """Database operation error"""
    def __init__(self, message: str = "Database operation failed"):
        super().__init__(message, status_code=500)


class ResourceNotFoundError(ALPRException):
    """Resource not found error"""
    def __init__(self, resource: str, identifier: str):
        message = f"{resource} with identifier '{identifier}' not found"
        super().__init__(message, status_code=404)


class ValidationError(ALPRException):
    """Validation error"""
    def __init__(self, message: str):
        super().__init__(message, status_code=422)


class CameraConnectionError(ALPRException):
    """Camera connection error"""
    def __init__(self, message: str = "Failed to connect to camera"):
        super().__init__(message, status_code=503)


class ALPRProcessingError(ALPRException):
    """ALPR processing error"""
    def __init__(self, message: str = "ALPR processing failed"):
        super().__init__(message, status_code=500)



async def alpr_exception_handler(request: Request, exc: ALPRException):
    """Handle custom ALPR exceptions"""
    logger.error(f"ALPR Exception: {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "message": exc.message,
            "path": str(request.url)
        }
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": " -> ".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"Validation error: {errors}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "ValidationError",
            "message": "Invalid request data",
            "details": errors
        }
    )


async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    """Handle database errors"""
    logger.error(f"Database error: {str(exc)}")
    logger.debug(traceback.format_exc())
    
    if isinstance(exc, IntegrityError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": "DatabaseIntegrityError",
                "message": "Data integrity constraint violated",
                "detail": "The operation conflicts with existing data"
            }
        )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "DatabaseError",
            "message": "A database error occurred",
            "detail": "Please try again or contact support"
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle all other exceptions"""
    logger.error(f"Unhandled exception: {str(exc)}")
    logger.debug(traceback.format_exc())
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred",
            "detail": str(exc) if logger.level == "DEBUG" else "Please contact support"
        }
    )


def register_error_handlers(app):
    """
    Register all error handlers with FastAPI app
    
    Usage:
        from app.core.error_handlers import register_error_handlers
        register_error_handlers(app)
    """
    app.add_exception_handler(ALPRException, alpr_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(SQLAlchemyError, database_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
    
    logger.info("Error handlers registered")