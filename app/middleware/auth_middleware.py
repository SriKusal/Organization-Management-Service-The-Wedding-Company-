"""
JWT authentication middleware for protected endpoints.
"""
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging

from app.services.auth_service import AuthService
from app.core.exceptions import AuthenticationError, AuthorizationError

logger = logging.getLogger(__name__)
security = HTTPBearer()


class AuthMiddleware:
    """JWT authentication middleware for validating tokens and user authorization."""
    
    def __init__(self, auth_service: Optional[AuthService] = None):
        """
        Initialize auth middleware.
        
        Args:
            auth_service: Optional auth service instance
        """
        self.auth_service = auth_service or AuthService()
    
    async def get_current_user(
        self,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ) -> dict:
        """
        Validate JWT token and return current user information.
        
        Args:
            credentials: HTTP authorization credentials containing JWT token
            
        Returns:
            Dict containing user information
            
        Raises:
            HTTPException: If token is invalid or user not found
        """
        try:
            token = credentials.credentials
            user_info = await self.auth_service.validate_token_and_get_user(token)
            
            if not user_info:
                logger.warning("Token validation failed: invalid or expired token")
                raise AuthenticationError(
                    message="Invalid or expired token",
                    details={"token_provided": bool(token)}
                )
            
            logger.debug(f"Token validated for user: {user_info['email']}")
            return user_info
            
        except AuthenticationError:
            raise
        except Exception as e:
            logger.error(f"Token validation error: {str(e)}")
            raise AuthenticationError(
                message="Authentication failed",
                details={"original_error": str(e)}
            )
    
    async def verify_organization_access(
        self,
        user_info: dict,
        organization_name: str
    ) -> bool:
        """
        Verify that the authenticated user has access to the specified organization.
        
        Args:
            user_info: User information from token validation
            organization_name: Name of organization to check access for
            
        Returns:
            bool: True if user has access, False otherwise
        """
        try:
            # Get organization by name to check admin user ID
            from app.repositories.organization_repository import OrganizationRepository
            org_repository = OrganizationRepository()
            
            organization = await org_repository.get_organization_by_name(organization_name)
            if not organization:
                logger.warning(f"Organization not found: {organization_name}")
                return False
            
            # Check if user is the admin for this organization
            user_authorized = user_info['user_id'] == str(organization['admin_user_id'])
            
            if not user_authorized:
                logger.warning(f"User {user_info['email']} not authorized for organization {organization_name}")
            
            return user_authorized
            
        except Exception as e:
            logger.error(f"Error verifying organization access: {str(e)}")
            return False
    
    async def require_organization_admin(
        self,
        organization_name: str,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ) -> dict:
        """
        Require that the authenticated user is the admin for the specified organization.
        
        Args:
            organization_name: Name of organization to check admin access for
            credentials: HTTP authorization credentials containing JWT token
            
        Returns:
            Dict containing user information if authorized
            
        Raises:
            HTTPException: If not authenticated or not authorized for organization
        """
        # First validate the token and get user info
        user_info = await self.get_current_user(credentials)
        
        # Then verify organization access
        has_access = await self.verify_organization_access(user_info, organization_name)
        
        if not has_access:
            raise AuthorizationError(
                message=f"Not authorized to access organization '{organization_name}'",
                details={"organization_name": organization_name}
            )
        
        return user_info


# Dependency functions for FastAPI
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """FastAPI dependency for getting current authenticated user."""
    auth_middleware = AuthMiddleware()
    return await auth_middleware.get_current_user(credentials)

async def get_auth_service() -> AuthService:
    """FastAPI dependency for getting auth service."""
    return AuthService()