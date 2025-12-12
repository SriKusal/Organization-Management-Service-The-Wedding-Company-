"""
Pydantic models for API requests with enhanced security validation.
"""
from pydantic import BaseModel, Field, EmailStr, field_validator, ValidationError
from typing import Optional
import re
import html


class CreateOrgRequest(BaseModel):
    """Request model for creating a new organization."""
    
    organization_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the organization (must be unique)"
    )
    admin_email: EmailStr = Field(
        ...,
        description="Email address for the admin user"
    )
    admin_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Password for the admin user (minimum 8 characters)"
    )
    
    @field_validator('organization_name')
    @classmethod
    def validate_organization_name(cls, v):
        """Validate organization name format with security checks."""
        if not v or not v.strip():
            raise ValueError('Organization name cannot be empty or whitespace only')
        
        # Security validation - check for dangerous patterns
        cls._validate_security_patterns(v)
        
        # Sanitize and validate format
        sanitized = v.strip()
        
        # Only allow alphanumeric characters, spaces, hyphens, and underscores
        if not re.match(r'^[a-zA-Z0-9\s\-_]+$', sanitized):
            raise ValueError('Organization name can only contain letters, numbers, spaces, hyphens, and underscores')
        
        # Check for consecutive special characters
        if re.search(r'[-_\s]{2,}', sanitized):
            raise ValueError('Organization name cannot contain consecutive special characters')
        
        # Check that it doesn't start or end with special characters
        if re.match(r'^[-_\s]', sanitized) or re.search(r'[-_\s]$', sanitized):
            raise ValueError('Organization name cannot start or end with special characters')
        
        return sanitized
    
    @field_validator('admin_password')
    @classmethod
    def validate_admin_password(cls, v):
        """Validate admin password with security checks."""
        if not v:
            raise ValueError('Password cannot be empty')
        
        # Check for null bytes and control characters
        if re.search(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', v):
            raise ValueError('Password contains invalid characters')
        
        # Check password strength
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        if not re.search(r'[a-zA-Z]', v):
            raise ValueError('Password must contain at least one letter')
        
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one number')
        
        # Check for common weak passwords
        weak_passwords = [
            'password', '123456', '123456789', 'qwerty', 'abc123',
            'password123', 'admin', 'letmein', 'welcome', 'monkey'
        ]
        
        if v.lower() in weak_passwords:
            raise ValueError('Password is too common and easily guessable')
        
        return v
    
    @staticmethod
    def _validate_security_patterns(value: str):
        """Validate input against security threats."""
        # Check for script injection patterns
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
            r'<iframe[^>]*>.*?</iframe>',
            r'expression\s*\(',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous content')
        
        # Check for SQL injection patterns
        sql_patterns = [
            r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)',
            r'(--|#|/\*|\*/)',
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous SQL patterns')
        
        # Check for NoSQL injection patterns
        nosql_patterns = [
            r'\$where', r'\$ne', r'\$gt', r'\$lt', r'\$regex',
            r'\$or', r'\$and', r'\$not', r'\$nor'
        ]
        
        for pattern in nosql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous NoSQL patterns')
        
        # Check for path traversal
        if re.search(r'\.\.[\\/]', value):
            raise ValueError('Input contains path traversal patterns')
        
        # Check for null bytes
        if '\x00' in value:
            raise ValueError('Input contains null bytes')


class UpdateOrgRequest(BaseModel):
    """Request model for updating an organization."""
    
    current_organization_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Current name of the organization"
    )
    new_organization_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="New name for the organization (optional)"
    )
    
    @field_validator('current_organization_name', 'new_organization_name')
    @classmethod
    def validate_organization_names(cls, v):
        """Validate organization name format with security checks."""
        if v is not None:
            if not v or not v.strip():
                raise ValueError('Organization name cannot be empty or whitespace only')
            
            # Security validation - check for dangerous patterns
            cls._validate_security_patterns(v)
            
            # Sanitize and validate format
            sanitized = v.strip()
            
            # Only allow alphanumeric characters, spaces, hyphens, and underscores
            if not re.match(r'^[a-zA-Z0-9\s\-_]+$', sanitized):
                raise ValueError('Organization name can only contain letters, numbers, spaces, hyphens, and underscores')
            
            # Check for consecutive special characters
            if re.search(r'[-_\s]{2,}', sanitized):
                raise ValueError('Organization name cannot contain consecutive special characters')
            
            # Check that it doesn't start or end with special characters
            if re.match(r'^[-_\s]', sanitized) or re.search(r'[-_\s]$', sanitized):
                raise ValueError('Organization name cannot start or end with special characters')
            
            return sanitized
        return v
    
    @staticmethod
    def _validate_security_patterns(value: str):
        """Validate input against security threats."""
        # Check for script injection patterns
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
            r'<iframe[^>]*>.*?</iframe>',
            r'expression\s*\(',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous content')
        
        # Check for SQL injection patterns
        sql_patterns = [
            r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)',
            r'(--|#|/\*|\*/)',
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous SQL patterns')
        
        # Check for NoSQL injection patterns
        nosql_patterns = [
            r'\$where', r'\$ne', r'\$gt', r'\$lt', r'\$regex',
            r'\$or', r'\$and', r'\$not', r'\$nor'
        ]
        
        for pattern in nosql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous NoSQL patterns')
        
        # Check for path traversal
        if re.search(r'\.\.[\\/]', value):
            raise ValueError('Input contains path traversal patterns')
        
        # Check for null bytes
        if '\x00' in value:
            raise ValueError('Input contains null bytes')


class LoginRequest(BaseModel):
    """Request model for admin user login."""
    
    email: EmailStr = Field(
        ...,
        description="Admin user email address"
    )
    password: str = Field(
        ...,
        min_length=1,
        description="Admin user password"
    )
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        """Validate password with security checks."""
        if not v:
            raise ValueError('Password cannot be empty')
        
        # Check for null bytes and control characters
        if re.search(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', v):
            raise ValueError('Password contains invalid characters')
        
        return v


class GetOrgRequest(BaseModel):
    """Request model for retrieving organization details."""
    
    organization_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the organization to retrieve"
    )
    
    @field_validator('organization_name')
    @classmethod
    def validate_organization_name(cls, v):
        """Validate organization name format with security checks."""
        if not v or not v.strip():
            raise ValueError('Organization name cannot be empty or whitespace only')
        
        # Security validation - check for dangerous patterns
        cls._validate_security_patterns(v)
        
        return v.strip()
    
    @staticmethod
    def _validate_security_patterns(value: str):
        """Validate input against security threats."""
        # Check for script injection patterns
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous content')
        
        # Check for SQL injection patterns
        sql_patterns = [
            r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)',
            r'(--|#|/\*|\*/)',
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous SQL patterns')
        
        # Check for null bytes
        if '\x00' in value:
            raise ValueError('Input contains null bytes')


class DeleteOrgRequest(BaseModel):
    """Request model for deleting an organization."""
    
    organization_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the organization to delete"
    )
    
    @field_validator('organization_name')
    @classmethod
    def validate_organization_name(cls, v):
        """Validate organization name format with security checks."""
        if not v or not v.strip():
            raise ValueError('Organization name cannot be empty or whitespace only')
        
        # Security validation - check for dangerous patterns
        cls._validate_security_patterns(v)
        
        return v.strip()
    
    @staticmethod
    def _validate_security_patterns(value: str):
        """Validate input against security threats."""
        # Check for script injection patterns
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',
            r'javascript:',
            r'on\w+\s*=',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous content')
        
        # Check for SQL injection patterns
        sql_patterns = [
            r'(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION|SCRIPT)\b)',
            r'(--|#|/\*|\*/)',
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError('Input contains potentially dangerous SQL patterns')
        
        # Check for null bytes
        if '\x00' in value:
            raise ValueError('Input contains null bytes')