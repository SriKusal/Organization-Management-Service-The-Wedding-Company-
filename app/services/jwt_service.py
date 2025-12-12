"""
JWT token management utilities for authentication.
"""
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from app.core.config import settings


class JWTService:
    """Service for JWT token generation and validation."""
    
    @staticmethod
    def generate_token(admin_user_id: str, organization_id: str) -> str:
        """
        Generate a JWT token containing admin and organization identifiers.
        
        Args:
            admin_user_id: The admin user's unique identifier
            organization_id: The organization's unique identifier
            
        Returns:
            JWT token as a string
        """
        # Calculate expiration time
        expiration = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expiration_hours)
        
        # Create payload with admin and organization identifiers
        payload = {
            "admin_user_id": admin_user_id,
            "organization_id": organization_id,
            "exp": expiration,
            "iat": datetime.now(timezone.utc)
        }
        
        # Generate and return token
        return jwt.encode(
            payload, 
            settings.jwt_secret_key, 
            algorithm=settings.jwt_algorithm
        )
    
    @staticmethod
    def validate_token(token: str) -> Optional[Dict[str, Any]]:
        """
        Validate a JWT token and extract payload.
        
        Args:
            token: JWT token string to validate
            
        Returns:
            Token payload if valid, None if invalid
        """
        try:
            payload = jwt.decode(
                token, 
                settings.jwt_secret_key, 
                algorithms=[settings.jwt_algorithm]
            )
            return payload
        except JWTError:
            return None
    
    @staticmethod
    def extract_admin_user_id(token: str) -> Optional[str]:
        """
        Extract admin user ID from a valid JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Admin user ID if token is valid, None otherwise
        """
        payload = JWTService.validate_token(token)
        return payload.get("admin_user_id") if payload else None
    
    @staticmethod
    def extract_organization_id(token: str) -> Optional[str]:
        """
        Extract organization ID from a valid JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Organization ID if token is valid, None otherwise
        """
        payload = JWTService.validate_token(token)
        return payload.get("organization_id") if payload else None