"""
Authentication service for login credential validation and JWT token management.
"""
import logging
from typing import Optional, Dict, Any
from pymongo.errors import PyMongoError
from app.repositories.user_repository import UserRepository
from app.services.password_service import PasswordService
from app.services.jwt_service import JWTService
from app.core.exceptions import (
    AuthenticationError,
    InternalServerError
)

logger = logging.getLogger(__name__)


class AuthService:
    """Service for authentication logic integrating password verification and JWT tokens."""
    
    def __init__(self, user_repository: Optional[UserRepository] = None):
        """
        Initialize authentication service.
        
        Args:
            user_repository: Optional user repository instance
        """
        self.user_repository = user_repository or UserRepository()
        self.password_service = PasswordService()
        self.jwt_service = JWTService()
    
    async def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate user with email and password credentials.
        
        Args:
            email: User's email address
            password: Plain text password
            
        Returns:
            Dict containing authentication result with JWT token if successful, None if failed
        """
        try:
            # Get user by email
            user = await self.user_repository.get_user_by_email(email)
            if not user:
                logger.debug(f"Authentication failed: user not found for email {email}")
                return None
            
            # Verify password against stored hash
            if not self.password_service.verify_password(password, user['password_hash']):
                logger.debug(f"Authentication failed: invalid password for email {email}")
                return None
            
            # Generate JWT token with admin and organization identifiers
            token = self.jwt_service.generate_token(
                admin_user_id=str(user['_id']),
                organization_id=str(user['organization_id'])
            )
            
            logger.info(f"User authenticated successfully: {email}")
            
            return {
                'user_id': str(user['_id']),
                'email': user['email'],
                'organization_id': str(user['organization_id']),
                'token': token
            }
            
        except PyMongoError as e:
            logger.error(f"Database error during authentication for {email}: {str(e)}")
            raise InternalServerError(
                message="Database error during authentication",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error during authentication for {email}: {str(e)}")
            raise InternalServerError(
                message="Unexpected error during authentication",
                details={"original_error": str(e)}
            )
    
    async def validate_token_and_get_user(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Validate JWT token and retrieve associated user information.
        
        Args:
            token: JWT token string
            
        Returns:
            Dict containing user information if token is valid, None otherwise
        """
        try:
            # Validate token and extract payload
            payload = self.jwt_service.validate_token(token)
            if not payload:
                logger.debug("Token validation failed: invalid or expired token")
                return None
            
            # Extract admin user ID from token
            admin_user_id = payload.get('admin_user_id')
            if not admin_user_id:
                logger.debug("Token validation failed: missing admin_user_id in payload")
                return None
            
            # Get user from database to ensure they still exist
            from bson import ObjectId
            user = await self.user_repository.get_user_by_id(ObjectId(admin_user_id))
            if not user:
                logger.debug(f"Token validation failed: user not found for ID {admin_user_id}")
                return None
            
            return {
                'user_id': str(user['_id']),
                'email': user['email'],
                'organization_id': str(user['organization_id']),
                'token_payload': payload
            }
            
        except PyMongoError as e:
            logger.error(f"Database error during token validation: {str(e)}")
            raise InternalServerError(
                message="Database error during token validation",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error during token validation: {str(e)}")
            raise InternalServerError(
                message="Unexpected error during token validation",
                details={"original_error": str(e)}
            )
    
    def extract_organization_id_from_token(self, token: str) -> Optional[str]:
        """
        Extract organization ID from JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Organization ID if token is valid, None otherwise
        """
        return self.jwt_service.extract_organization_id(token)
    
    def extract_admin_user_id_from_token(self, token: str) -> Optional[str]:
        """
        Extract admin user ID from JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Admin user ID if token is valid, None otherwise
        """
        return self.jwt_service.extract_admin_user_id(token)