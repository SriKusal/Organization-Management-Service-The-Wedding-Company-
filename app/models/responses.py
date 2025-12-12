"""
Pydantic models for API responses.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class OrganizationMetadata(BaseModel):
    """Organization metadata model for responses."""
    
    organization_name: str = Field(
        ...,
        description="Name of the organization"
    )
    collection_name: str = Field(
        ...,
        description="MongoDB collection name for the organization"
    )
    admin_user_id: str = Field(
        ...,
        description="ID of the admin user for this organization"
    )
    created_at: datetime = Field(
        ...,
        description="Timestamp when the organization was created"
    )
    updated_at: datetime = Field(
        ...,
        description="Timestamp when the organization was last updated"
    )


class CreateOrgResponse(BaseModel):
    """Response model for organization creation."""
    
    success: bool = Field(
        True,
        description="Indicates if the operation was successful"
    )
    message: str = Field(
        ...,
        description="Success message"
    )
    organization: OrganizationMetadata = Field(
        ...,
        description="Created organization metadata"
    )


class GetOrgResponse(BaseModel):
    """Response model for organization retrieval."""
    
    success: bool = Field(
        True,
        description="Indicates if the operation was successful"
    )
    organization: OrganizationMetadata = Field(
        ...,
        description="Organization metadata"
    )


class UpdateOrgResponse(BaseModel):
    """Response model for organization updates."""
    
    success: bool = Field(
        True,
        description="Indicates if the operation was successful"
    )
    message: str = Field(
        ...,
        description="Success message"
    )
    organization: OrganizationMetadata = Field(
        ...,
        description="Updated organization metadata"
    )


class DeleteOrgResponse(BaseModel):
    """Response model for organization deletion."""
    
    success: bool = Field(
        True,
        description="Indicates if the operation was successful"
    )
    message: str = Field(
        ...,
        description="Success message"
    )


class LoginResponse(BaseModel):
    """Response model for admin user login."""
    
    success: bool = Field(
        True,
        description="Indicates if the login was successful"
    )
    access_token: str = Field(
        ...,
        description="JWT access token for authentication"
    )
    token_type: str = Field(
        "bearer",
        description="Type of the token"
    )
    organization_name: str = Field(
        ...,
        description="Name of the organization the admin belongs to"
    )


class ErrorResponse(BaseModel):
    """Standard error response model."""
    
    success: bool = Field(
        False,
        description="Indicates the operation failed"
    )
    error: str = Field(
        ...,
        description="Error code or type"
    )
    message: str = Field(
        ...,
        description="Human readable error message"
    )
    details: Optional[dict] = Field(
        None,
        description="Optional additional error context"
    )