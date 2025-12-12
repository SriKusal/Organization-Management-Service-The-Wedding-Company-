"""
Organization service for business logic operations including creation, retrieval, update, and deletion.
"""
import logging
from typing import Optional, Dict, Any
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, PyMongoError
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.repositories.collection_manager import CollectionManager
from app.services.password_service import PasswordService
from app.services.validation_service import ValidationService
from app.models.requests import CreateOrgRequest, UpdateOrgRequest
from app.models.responses import OrganizationMetadata
from app.core.exceptions import (
    ValidationError,
    OrganizationNotFoundError,
    OrganizationAlreadyExistsError,
    AuthorizationError,
    InternalServerError
)

logger = logging.getLogger(__name__)


class OrganizationService:
    """Service for organization business logic with validation and multi-step operations."""
    
    def __init__(
        self,
        org_repository: Optional[OrganizationRepository] = None,
        user_repository: Optional[UserRepository] = None,
        collection_manager: Optional[CollectionManager] = None,
        validation_service: Optional[ValidationService] = None
    ):
        """
        Initialize organization service with repositories.
        
        Args:
            org_repository: Optional organization repository instance
            user_repository: Optional user repository instance
            collection_manager: Optional collection manager instance
            validation_service: Optional validation service instance
        """
        self.org_repository = org_repository or OrganizationRepository()
        self.user_repository = user_repository or UserRepository()
        self.collection_manager = collection_manager or CollectionManager()
        self.validation_service = validation_service or ValidationService(self.org_repository)
        self.password_service = PasswordService()
    
    async def create_organization(self, request: CreateOrgRequest) -> Dict[str, Any]:
        """
        Create a new organization with validation, collection creation, and admin user setup.
        
        Args:
            request: Organization creation request data
            
        Returns:
            Dict containing created organization metadata
            
        Raises:
            ValueError: If organization name already exists or validation fails
            Exception: If any step in the creation process fails
        """
        try:
            # Step 1: Comprehensive validation of the request
            validation_result = await self.validation_service.validate_create_organization_request(
                request.organization_name,
                request.admin_email,
                request.admin_password
            )
            
            if not validation_result['valid']:
                error_message = "; ".join(validation_result['errors'])
                raise ValidationError(
                    message=f"Validation failed: {error_message}",
                    details={"validation_errors": validation_result['errors']}
                )
            
            # Use sanitized values from validation
            sanitized_values = validation_result['sanitized_values']
            organization_name = sanitized_values['organization_name']
            admin_email = sanitized_values['admin_email']
            
            # Step 2: Create MongoDB collection for the organization
            collection_name = await self.collection_manager.create_collection(organization_name)
            
            # Step 3: Hash admin password securely
            password_hash = self.password_service.hash_password(request.admin_password)
            
            # Step 4: Create admin user record (we need org_id, so we'll update after org creation)
            # For now, create a placeholder organization_id that we'll update
            temp_org_id = ObjectId()
            
            admin_user_data = {
                'email': admin_email,
                'password_hash': password_hash,
                'organization_id': temp_org_id
            }
            
            admin_user = await self.user_repository.create_user(admin_user_data)
            
            # Step 5: Create organization metadata in master database
            org_data = {
                '_id': temp_org_id,  # Use the same ID we used for the user
                'organization_name': organization_name,
                'collection_name': collection_name,
                'admin_user_id': admin_user['_id']
            }
            
            organization = await self.org_repository.create_organization(org_data)
            
            logger.info(f"Successfully created organization: {organization_name}")
            
            return self._format_organization_metadata(organization)
            
        except DuplicateKeyError as e:
            logger.error(f"Duplicate key error during organization creation: {str(e)}")
            # Clean up any partially created resources
            await self._cleanup_failed_creation(request.organization_name, request.admin_email)
            raise OrganizationAlreadyExistsError(
                organization_name=request.organization_name,
                details={"original_error": str(e)}
            )
        
        except (ValidationError, OrganizationAlreadyExistsError):
            # Re-raise custom exceptions without modification
            raise
        
        except PyMongoError as e:
            logger.error(f"Database error creating organization {request.organization_name}: {str(e)}")
            # Clean up any partially created resources
            await self._cleanup_failed_creation(request.organization_name, request.admin_email)
            raise InternalServerError(
                message="Database error during organization creation",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error creating organization {request.organization_name}: {str(e)}")
            # Clean up any partially created resources
            await self._cleanup_failed_creation(request.organization_name, request.admin_email)
            raise InternalServerError(
                message="Unexpected error during organization creation",
                details={"original_error": str(e)}
            )
    
    async def get_organization(self, organization_name: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve organization details by name.
        
        Args:
            organization_name: Name of the organization to retrieve
            
        Returns:
            Dict containing organization metadata or None if not found
        """
        try:
            organization = await self.org_repository.get_organization_by_name(organization_name)
            
            if organization:
                logger.debug(f"Retrieved organization: {organization_name}")
                return self._format_organization_metadata(organization)
            else:
                logger.debug(f"Organization not found: {organization_name}")
                return None
                
        except PyMongoError as e:
            logger.error(f"Database error retrieving organization {organization_name}: {str(e)}")
            raise InternalServerError(
                message="Database error during organization retrieval",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error retrieving organization {organization_name}: {str(e)}")
            raise InternalServerError(
                message="Unexpected error during organization retrieval",
                details={"original_error": str(e)}
            )
    
    async def update_organization(self, request: UpdateOrgRequest) -> Dict[str, Any]:
        """
        Update organization details with data migration for name changes.
        
        Args:
            request: Organization update request data
            
        Returns:
            Dict containing updated organization metadata
            
        Raises:
            ValueError: If organization not found or new name already exists
            Exception: If update or migration fails
        """
        try:
            # Comprehensive validation of the update request
            validation_result = await self.validation_service.validate_update_organization_request(
                request.current_organization_name,
                request.new_organization_name
            )
            
            if not validation_result['valid']:
                error_message = "; ".join(validation_result['errors'])
                raise ValidationError(
                    message=f"Validation failed: {error_message}",
                    details={"validation_errors": validation_result['errors']}
                )
            
            # Get current organization (validation already confirmed it exists)
            current_org = await self.org_repository.get_organization_by_name(request.current_organization_name)
            
            # If no new name provided, nothing to update
            if not request.new_organization_name:
                logger.debug(f"No updates requested for organization: {request.current_organization_name}")
                return self._format_organization_metadata(current_org)
            
            # Use sanitized new name from validation
            sanitized_values = validation_result['sanitized_values']
            new_organization_name = sanitized_values.get('new_organization_name', request.new_organization_name)
            
            # If new name is the same as current, no change needed
            if new_organization_name == request.current_organization_name:
                logger.debug(f"New name same as current for organization: {request.current_organization_name}")
                return self._format_organization_metadata(current_org)
            
            # Create new collection with updated name
            new_collection_name = await self.collection_manager.create_collection(new_organization_name)
            
            # Migrate data from old collection to new collection
            old_collection_name = current_org['collection_name']
            migrated_count = await self.collection_manager.migrate_collection_data(
                old_collection_name, 
                new_collection_name
            )
            
            logger.info(f"Migrated {migrated_count} documents from {old_collection_name} to {new_collection_name}")
            
            # Update organization metadata in master database
            update_data = {
                'organization_name': new_organization_name,
                'collection_name': new_collection_name
            }
            
            updated_org = await self.org_repository.update_organization(
                request.current_organization_name, 
                update_data
            )
            
            if not updated_org:
                raise InternalServerError(
                    message=f"Failed to update organization metadata for '{request.current_organization_name}'",
                    details={"organization_name": request.current_organization_name}
                )
            
            # Remove old collection after successful migration
            await self.collection_manager.delete_collection(old_collection_name)
            
            logger.info(f"Successfully updated organization from '{request.current_organization_name}' to '{new_organization_name}'")
            
            return self._format_organization_metadata(updated_org)
            
        except (ValidationError, InternalServerError):
            # Re-raise custom exceptions without modification
            raise
        
        except PyMongoError as e:
            logger.error(f"Database error updating organization {request.current_organization_name}: {str(e)}")
            raise InternalServerError(
                message="Database error during organization update",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error updating organization {request.current_organization_name}: {str(e)}")
            raise InternalServerError(
                message="Unexpected error during organization update",
                details={"original_error": str(e)}
            )
    
    async def delete_organization(self, organization_name: str, admin_user_id: str) -> bool:
        """
        Delete organization with authorization check and complete cleanup.
        
        Args:
            organization_name: Name of organization to delete
            admin_user_id: ID of the requesting admin user for authorization
            
        Returns:
            bool: True if organization was deleted successfully
            
        Raises:
            ValueError: If organization not found or user not authorized
            Exception: If deletion fails
        """
        try:
            # Get organization to verify it exists and get admin user ID
            organization = await self.org_repository.get_organization_by_name(organization_name)
            if not organization:
                raise OrganizationNotFoundError(organization_name)
            
            # Verify the requesting user is the admin for this organization
            if str(organization['admin_user_id']) != admin_user_id:
                raise AuthorizationError(
                    message=f"User {admin_user_id} is not authorized to delete organization '{organization_name}'",
                    details={"organization_name": organization_name, "user_id": admin_user_id}
                )
            
            # Delete the organization's collection
            collection_deleted = await self.collection_manager.delete_collection(organization['collection_name'])
            if not collection_deleted:
                logger.warning(f"Collection {organization['collection_name']} was not found during deletion")
            
            # Delete organization metadata from master database
            org_deleted = await self.org_repository.delete_organization(organization_name)
            if not org_deleted:
                raise InternalServerError(
                    message=f"Failed to delete organization metadata for '{organization_name}'",
                    details={"organization_name": organization_name}
                )
            
            # Delete admin user
            admin_user = await self.user_repository.get_user_by_id(organization['admin_user_id'])
            if admin_user:
                user_deleted = await self.user_repository.delete_user(admin_user['email'])
                if not user_deleted:
                    logger.warning(f"Admin user {admin_user['email']} was not found during deletion")
            
            logger.info(f"Successfully deleted organization: {organization_name}")
            return True
            
        except (OrganizationNotFoundError, AuthorizationError, InternalServerError):
            # Re-raise custom exceptions without modification
            raise
        
        except PyMongoError as e:
            logger.error(f"Database error deleting organization {organization_name}: {str(e)}")
            raise InternalServerError(
                message="Database error during organization deletion",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error deleting organization {organization_name}: {str(e)}")
            raise InternalServerError(
                message="Unexpected error during organization deletion",
                details={"original_error": str(e)}
            )
    
    async def validate_organization_name_uniqueness(self, organization_name: str, exclude_current: Optional[str] = None) -> bool:
        """
        Validate that organization name is unique across all existing organizations.
        
        Args:
            organization_name: Name to validate
            exclude_current: Optional current name to exclude from uniqueness check (for updates)
            
        Returns:
            bool: True if name is unique, False if it already exists
        """
        try:
            validation_result = await self.validation_service.validate_organization_name_uniqueness(
                organization_name, exclude_current
            )
            return validation_result['valid']
            
        except PyMongoError as e:
            logger.error(f"Database error validating organization name uniqueness for {organization_name}: {str(e)}")
            raise InternalServerError(
                message="Database error during validation",
                details={"original_error": str(e)}
            )
        
        except Exception as e:
            logger.error(f"Unexpected error validating organization name uniqueness for {organization_name}: {str(e)}")
            raise InternalServerError(
                message="Unexpected error during validation",
                details={"original_error": str(e)}
            )
    
    def _format_organization_metadata(self, org_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format organization data for API responses.
        
        Args:
            org_data: Raw organization data from database
            
        Returns:
            Dict formatted for API response
        """
        return {
            'organization_name': org_data['organization_name'],
            'collection_name': org_data['collection_name'],
            'admin_user_id': str(org_data['admin_user_id']),
            'created_at': org_data['created_at'],
            'updated_at': org_data['updated_at']
        }
    
    async def _cleanup_failed_creation(self, organization_name: str, admin_email: str) -> None:
        """
        Clean up resources from a failed organization creation.
        
        Args:
            organization_name: Name of the organization that failed to create
            admin_email: Email of the admin user that may have been created
        """
        try:
            # Try to delete the collection if it was created
            collection_name = self.collection_manager.generate_collection_name(organization_name)
            if await self.collection_manager.collection_exists(collection_name):
                await self.collection_manager.delete_collection(collection_name)
                logger.debug(f"Cleaned up collection: {collection_name}")
            
            # Try to delete the admin user if it was created
            if await self.user_repository.user_exists(admin_email):
                await self.user_repository.delete_user(admin_email)
                logger.debug(f"Cleaned up admin user: {admin_email}")
            
            # Try to delete organization metadata if it was created
            if await self.org_repository.organization_exists(organization_name):
                await self.org_repository.delete_organization(organization_name)
                logger.debug(f"Cleaned up organization: {organization_name}")
                
        except Exception as cleanup_error:
            logger.error(f"Error during cleanup for {organization_name}: {str(cleanup_error)}")
            # Don't raise cleanup errors as they're secondary to the main error