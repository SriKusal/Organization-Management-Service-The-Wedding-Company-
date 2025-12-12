"""
Organization management API endpoints.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
import logging

from app.models.requests import CreateOrgRequest, UpdateOrgRequest, GetOrgRequest, DeleteOrgRequest
from app.models.responses import (
    CreateOrgResponse, GetOrgResponse, UpdateOrgResponse, DeleteOrgResponse, 
    ErrorResponse, OrganizationMetadata
)
from app.services.organization_service import OrganizationService
from app.middleware.auth_middleware import get_current_user
from app.core.exceptions import OrganizationNotFoundError

logger = logging.getLogger(__name__)
router = APIRouter()

# Dependency to get organization service
def get_organization_service() -> OrganizationService:
    return OrganizationService()

@router.post("/create", response_model=CreateOrgResponse, responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def create_organization(
    request: CreateOrgRequest,
    org_service: OrganizationService = Depends(get_organization_service)
):
    """Create a new organization with admin user and dedicated collection."""
    logger.info(f"Creating organization: {request.organization_name}")
    
    # Create organization using service - exceptions are handled by global handlers
    organization_data = await org_service.create_organization(request)
    
    # Convert to response model
    org_metadata = OrganizationMetadata(**organization_data)
    
    return CreateOrgResponse(
        success=True,
        message=f"Organization '{request.organization_name}' created successfully",
        organization=org_metadata
    )

@router.get("/get", response_model=GetOrgResponse, responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def get_organization(
    organization_name: str = Query(..., description="Name of the organization to retrieve"),
    org_service: OrganizationService = Depends(get_organization_service)
):
    """Get organization details by name."""
    logger.info(f"Retrieving organization: {organization_name}")
    
    # Get organization using service
    organization_data = await org_service.get_organization(organization_name)
    
    if not organization_data:
        raise OrganizationNotFoundError(organization_name)
    
    # Convert to response model
    org_metadata = OrganizationMetadata(**organization_data)
    
    return GetOrgResponse(
        success=True,
        organization=org_metadata
    )

@router.put("/update", response_model=UpdateOrgResponse, responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def update_organization(
    request: UpdateOrgRequest,
    current_user: dict = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
):
    """Update organization details with authorization check."""
    from app.core.exceptions import AuthorizationError
    
    logger.info(f"Updating organization: {request.current_organization_name}")
    
    # Get current organization to verify user authorization
    current_org = await org_service.get_organization(request.current_organization_name)
    if not current_org:
        raise OrganizationNotFoundError(request.current_organization_name)
    
    # Verify user is authorized to update this organization
    if current_user['user_id'] != current_org['admin_user_id']:
        raise AuthorizationError(
            message="Not authorized to update this organization",
            details={"organization_name": request.current_organization_name}
        )
    
    # Update organization using service
    updated_organization = await org_service.update_organization(request)
    
    # Convert to response model
    org_metadata = OrganizationMetadata(**updated_organization)
    
    return UpdateOrgResponse(
        success=True,
        message=f"Organization updated successfully",
        organization=org_metadata
    )

@router.delete("/delete", response_model=DeleteOrgResponse, responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def delete_organization(
    organization_name: str = Query(..., description="Name of the organization to delete"),
    current_user: dict = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service)
):
    """Delete an organization with authentication and authorization checks."""
    logger.info(f"Deleting organization: {organization_name}")
    
    # Delete organization using service (includes authorization check)
    success = await org_service.delete_organization(organization_name, current_user['user_id'])
    
    return DeleteOrgResponse(
        success=True,
        message=f"Organization '{organization_name}' deleted successfully"
    )