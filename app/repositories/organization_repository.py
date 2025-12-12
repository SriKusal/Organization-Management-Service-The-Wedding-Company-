"""
Organization repository for CRUD operations on organization metadata.
"""
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)

class OrganizationRepository:
    """Repository for organization metadata operations in master database."""
    
    def __init__(self, database: Optional[AsyncIOMotorDatabase] = None):
        """
        Initialize repository with database connection.
        
        Args:
            database: Optional database instance, uses global if not provided
        """
        self.database = database or get_database()
        self.collection: AsyncIOMotorCollection = self.database.organizations

    async def create_organization(self, organization_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new organization record in master database.
        
        Args:
            organization_data: Dictionary containing organization fields
            
        Returns:
            Dict containing the created organization with _id
            
        Raises:
            DuplicateKeyError: If organization name already exists
            ValueError: If required fields are missing
        """
        # Validate required fields
        required_fields = ['organization_name', 'collection_name', 'admin_user_id']
        for field in required_fields:
            if field not in organization_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Add timestamps
        now = datetime.utcnow()
        organization_data.update({
            'created_at': now,
            'updated_at': now
        })
        
        try:
            result = await self.collection.insert_one(organization_data)
            organization_data['_id'] = result.inserted_id
            
            logger.info(f"Created organization: {organization_data['organization_name']}")
            return organization_data
            
        except DuplicateKeyError as e:
            logger.error(f"Organization name already exists: {organization_data['organization_name']}")
            raise DuplicateKeyError(f"Organization name '{organization_data['organization_name']}' already exists")

    async def get_organization_by_name(self, organization_name: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve organization by name from master database.
        
        Args:
            organization_name: Name of the organization to retrieve
            
        Returns:
            Dict containing organization data or None if not found
        """
        organization = await self.collection.find_one(
            {'organization_name': organization_name}
        )
        
        if organization:
            logger.debug(f"Found organization: {organization_name}")
        else:
            logger.debug(f"Organization not found: {organization_name}")
            
        return organization

    async def get_organization_by_id(self, organization_id: ObjectId) -> Optional[Dict[str, Any]]:
        """
        Retrieve organization by ID from master database.
        
        Args:
            organization_id: ObjectId of the organization
            
        Returns:
            Dict containing organization data or None if not found
        """
        organization = await self.collection.find_one({'_id': organization_id})
        
        if organization:
            logger.debug(f"Found organization by ID: {organization_id}")
        else:
            logger.debug(f"Organization not found by ID: {organization_id}")
            
        return organization

    async def update_organization(self, organization_name: str, update_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Update organization metadata in master database.
        
        Args:
            organization_name: Name of organization to update
            update_data: Dictionary containing fields to update
            
        Returns:
            Dict containing updated organization or None if not found
            
        Raises:
            DuplicateKeyError: If new organization name already exists
        """
        # Add updated timestamp
        update_data['updated_at'] = datetime.utcnow()
        
        try:
            result = await self.collection.find_one_and_update(
                {'organization_name': organization_name},
                {'$set': update_data},
                return_document=True  # Return updated document
            )
            
            if result:
                logger.info(f"Updated organization: {organization_name}")
            else:
                logger.warning(f"Organization not found for update: {organization_name}")
                
            return result
            
        except DuplicateKeyError as e:
            logger.error(f"Duplicate organization name in update: {update_data.get('organization_name')}")
            raise DuplicateKeyError(f"Organization name '{update_data.get('organization_name')}' already exists")

    async def delete_organization(self, organization_name: str) -> bool:
        """
        Delete organization from master database.
        
        Args:
            organization_name: Name of organization to delete
            
        Returns:
            bool: True if organization was deleted, False if not found
        """
        result = await self.collection.delete_one(
            {'organization_name': organization_name}
        )
        
        if result.deleted_count > 0:
            logger.info(f"Deleted organization: {organization_name}")
            return True
        else:
            logger.warning(f"Organization not found for deletion: {organization_name}")
            return False

    async def organization_exists(self, organization_name: str) -> bool:
        """
        Check if organization exists by name.
        
        Args:
            organization_name: Name to check
            
        Returns:
            bool: True if organization exists, False otherwise
        """
        count = await self.collection.count_documents(
            {'organization_name': organization_name}
        )
        return count > 0

    async def create_indexes(self) -> None:
        """Create necessary indexes for the organizations collection."""
        # Create unique index on organization_name
        await self.collection.create_index(
            'organization_name', 
            unique=True,
            name='organization_name_unique'
        )
        
        # Create index on admin_user_id for lookups
        await self.collection.create_index(
            'admin_user_id',
            name='admin_user_id_index'
        )
        
        logger.info("Created indexes for organizations collection")