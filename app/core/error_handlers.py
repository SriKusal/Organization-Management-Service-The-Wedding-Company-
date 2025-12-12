"""
Centralized error handlers for the Organization Management Service.
"""
import logging
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from pymongo.errors import (
    ConnectionFailure, 
    ServerSelectionTimeoutError, 
    DuplicateKeyError,
    PyMongoError
)
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import (
    OrganizationServiceException,
    ValidationError,
    DatabaseConnectionError,
    DatabaseTimeoutError,
    InternalServerError
)
from app.models.responses import ErrorResponse

logger = logging.getLogger(__name__)


async def organization_service_exception_handler(
    request: Request, 
    exc: OrganizationServiceException
) -> JSONResponse:
    """
    Handle custom organization service exceptions.
    
    Args:
        request: FastAPI request object
        exc: Organization service exception
        
    Returns:
        JSONResponse with error details
    """
    logger.warning(
        f"Organization service error: {exc.error_code} - {exc.message}",
        extra={
            "error_code": exc.error_code,
            "status_code": exc.status_code,
            "details": exc.details,
            "path": request.url.path,
            "method": request.method
        }
    )
    
    error_response = ErrorResponse(
        error=exc.error_code,
        message=exc.message,
        details=exc.details if exc.details else None
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump()
    )


async def database_connection_exception_handler(
    request: Request, 
    exc: ConnectionFailure
) -> JSONResponse:
    """
    Handle MongoDB connection failures.
    
    Args:
        request: FastAPI request object
        exc: MongoDB connection failure exception
        
    Returns:
        JSONResponse with error details
    """
    logger.error(
        f"Database connection error: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "exception_type": type(exc).__name__
        }
    )
    
    db_error = DatabaseConnectionError(
        message="Unable to connect to database. Please try again later.",
        details={"exception_type": type(exc).__name__}
    )
    
    error_response = ErrorResponse(
        error=db_error.error_code,
        message=db_error.message,
        details=db_error.details
    )
    
    return JSONResponse(
        status_code=db_error.status_code,
        content=error_response.model_dump()
    )


async def database_timeout_exception_handler(
    request: Request, 
    exc: ServerSelectionTimeoutError
) -> JSONResponse:
    """
    Handle MongoDB timeout errors.
    
    Args:
        request: FastAPI request object
        exc: MongoDB timeout exception
        
    Returns:
        JSONResponse with error details
    """
    logger.error(
        f"Database timeout error: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "exception_type": type(exc).__name__
        }
    )
    
    timeout_error = DatabaseTimeoutError(
        message="Database operation timed out. Please try again later.",
        details={"exception_type": type(exc).__name__}
    )
    
    error_response = ErrorResponse(
        error=timeout_error.error_code,
        message=timeout_error.message,
        details=timeout_error.details
    )
    
    return JSONResponse(
        status_code=timeout_error.status_code,
        content=error_response.model_dump()
    )


async def duplicate_key_exception_handler(
    request: Request, 
    exc: DuplicateKeyError
) -> JSONResponse:
    """
    Handle MongoDB duplicate key errors.
    
    Args:
        request: FastAPI request object
        exc: MongoDB duplicate key exception
        
    Returns:
        JSONResponse with error details
    """
    logger.warning(
        f"Duplicate key error: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "exception_type": type(exc).__name__
        }
    )
    
    # Extract field information from the error if possible
    error_details = {"exception_type": type(exc).__name__}
    if hasattr(exc, 'details') and exc.details:
        error_details.update(exc.details)
    
    validation_error = ValidationError(
        message="A resource with this information already exists",
        details=error_details
    )
    
    error_response = ErrorResponse(
        error=validation_error.error_code,
        message=validation_error.message,
        details=validation_error.details
    )
    
    return JSONResponse(
        status_code=validation_error.status_code,
        content=error_response.model_dump()
    )


async def pymongo_exception_handler(
    request: Request, 
    exc: PyMongoError
) -> JSONResponse:
    """
    Handle general PyMongo errors.
    
    Args:
        request: FastAPI request object
        exc: PyMongo exception
        
    Returns:
        JSONResponse with error details
    """
    logger.error(
        f"Database error: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "exception_type": type(exc).__name__
        }
    )
    
    internal_error = InternalServerError(
        message="A database error occurred. Please try again later.",
        details={"exception_type": type(exc).__name__}
    )
    
    error_response = ErrorResponse(
        error=internal_error.error_code,
        message=internal_error.message,
        details=internal_error.details
    )
    
    return JSONResponse(
        status_code=internal_error.status_code,
        content=error_response.model_dump()
    )


async def pydantic_validation_exception_handler(
    request: Request, 
    exc: PydanticValidationError
) -> JSONResponse:
    """
    Handle Pydantic validation errors.
    
    Args:
        request: FastAPI request object
        exc: Pydantic validation exception
        
    Returns:
        JSONResponse with error details
    """
    logger.warning(
        f"Request validation error: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "validation_errors": exc.errors()
        }
    )
    
    # Format validation errors for better user experience
    validation_details = {
        "validation_errors": [
            {
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            }
            for error in exc.errors()
        ]
    }
    
    validation_error = ValidationError(
        message="Request validation failed",
        details=validation_details
    )
    
    error_response = ErrorResponse(
        error=validation_error.error_code,
        message=validation_error.message,
        details=validation_error.details
    )
    
    return JSONResponse(
        status_code=validation_error.status_code,
        content=error_response.model_dump()
    )


async def http_exception_handler(
    request: Request, 
    exc: HTTPException
) -> JSONResponse:
    """
    Handle FastAPI HTTP exceptions with consistent format.
    
    Args:
        request: FastAPI request object
        exc: HTTP exception
        
    Returns:
        JSONResponse with error details
    """
    logger.warning(
        f"HTTP exception: {exc.status_code} - {exc.detail}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "status_code": exc.status_code
        }
    )
    
    # Map HTTP status codes to error codes
    error_code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        422: "UNPROCESSABLE_ENTITY",
        500: "INTERNAL_SERVER_ERROR"
    }
    
    error_code = error_code_map.get(exc.status_code, "HTTP_ERROR")
    
    error_response = ErrorResponse(
        error=error_code,
        message=str(exc.detail),
        details={"status_code": exc.status_code}
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump()
    )


async def general_exception_handler(
    request: Request, 
    exc: Exception
) -> JSONResponse:
    """
    Handle unexpected exceptions.
    
    Args:
        request: FastAPI request object
        exc: General exception
        
    Returns:
        JSONResponse with error details
    """
    logger.error(
        f"Unexpected error: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "exception_type": type(exc).__name__
        },
        exc_info=True
    )
    
    internal_error = InternalServerError(
        message="An unexpected error occurred. Please try again later.",
        details={"exception_type": type(exc).__name__}
    )
    
    error_response = ErrorResponse(
        error=internal_error.error_code,
        message=internal_error.message,
        details=internal_error.details
    )
    
    return JSONResponse(
        status_code=internal_error.status_code,
        content=error_response.model_dump()
    )