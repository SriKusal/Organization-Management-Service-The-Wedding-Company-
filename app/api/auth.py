"""
Authentication API endpoints.
"""
from fastapi import APIRouter, HTTPException, Depends
import logging
from bson import ObjectId

from app.models.requests import LoginRequest
from app.models.responses import LoginResponse, ErrorResponse
from app.services.auth_service import AuthService
from app.repositories.organization_repository import OrganizationRepository
from app.core.exceptions import AuthenticationError, InternalServerError

logger = logging.getLogger(__name__)
router = APIRouter()

# Dependency to get auth service
def get_auth_service() -> AuthService:
    return AuthService()

# Dependency to get organization repository
def get_organization_repository() -> OrganizationRepository:
    return OrganizationRepository()

@router.post("/login", response_model=LoginResponse, responses={401: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def admin_login(
    request: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
    org_repository: OrganizationRepository = Depends(get_organization_repository)
):
    """Admin user login with email and password credentials."""
    logger.info(f"Login attempt for email: {request.email}")
    
    # Authenticate user using auth service
    auth_result = await auth_service.authenticate_user(request.email, request.password)
    
    if not auth_result:
        logger.warning(f"Authentication failed for email: {request.email}")
        raise AuthenticationError(
            message="Invalid email or password",
            details={"email": request.email}
        )
    
    # Get organization name from organization_id
    organization_id = ObjectId(auth_result['organization_id'])
    organization = await org_repository.get_organization_by_id(organization_id)
    
    if not organization:
        logger.error(f"Organization not found for ID: {organization_id}")
        raise InternalServerError(
            message="Organization data not found",
            details={"organization_id": str(organization_id)}
        )
    
    logger.info(f"User authenticated successfully: {request.email}")
    
    return LoginResponse(
        success=True,
        access_token=auth_result['token'],
        token_type="bearer",
        organization_name=organization['organization_name']
    )