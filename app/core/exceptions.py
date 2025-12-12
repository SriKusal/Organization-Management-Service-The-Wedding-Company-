"""
Custom exceptions for the Organization Management Service.
"""
from typing import Optional, Dict, Any


class OrganizationServiceException(Exception):
    """Base exception for organization service errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "ORGANIZATION_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize organization service exception.
        
        Args:
            message: Human readable error message
            error_code: Machine readable error code
            status_code: HTTP status code
            details: Optional additional error context
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}


class ValidationError(OrganizationServiceException):
    """Exception for validation errors."""
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=400,
            details=details
        )


class OrganizationNotFoundError(OrganizationServiceException):
    """Exception for organization not found errors."""
    
    def __init__(
        self,
        organization_name: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=f"Organization '{organization_name}' not found",
            error_code="ORGANIZATION_NOT_FOUND",
            status_code=404,
            details=details
        )


class OrganizationAlreadyExistsError(OrganizationServiceException):
    """Exception for organization already exists errors."""
    
    def __init__(
        self,
        organization_name: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=f"Organization '{organization_name}' already exists",
            error_code="ORGANIZATION_ALREADY_EXISTS",
            status_code=400,
            details=details
        )


class AuthenticationError(OrganizationServiceException):
    """Exception for authentication errors."""
    
    def __init__(
        self,
        message: str = "Authentication failed",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_ERROR",
            status_code=401,
            details=details
        )


class AuthorizationError(OrganizationServiceException):
    """Exception for authorization errors."""
    
    def __init__(
        self,
        message: str = "Not authorized to perform this operation",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="AUTHORIZATION_ERROR",
            status_code=403,
            details=details
        )


class DatabaseConnectionError(OrganizationServiceException):
    """Exception for database connection errors."""
    
    def __init__(
        self,
        message: str = "Database connection failed",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="DATABASE_CONNECTION_ERROR",
            status_code=503,
            details=details
        )


class DatabaseTimeoutError(OrganizationServiceException):
    """Exception for database timeout errors."""
    
    def __init__(
        self,
        message: str = "Database operation timed out",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="DATABASE_TIMEOUT_ERROR",
            status_code=504,
            details=details
        )


class InternalServerError(OrganizationServiceException):
    """Exception for internal server errors."""
    
    def __init__(
        self,
        message: str = "Internal server error",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=message,
            error_code="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=details
        )