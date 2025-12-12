"""
Collection manager for dynamic MongoDB collection operations.
"""
import logging
import re
from typing import Optional, List, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection
from pymongo.errors import CollectionInvalid
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)

class CollectionManager:
    """Manager for dynamic MongoDB collection creation and operations."""
    
    def __init__(self, database: Optional[AsyncIOMotorDatabase] = None):
        """
        Initialize collection manager with database connection.
        
        Args:
            database: Optional database instance, uses global if not provided
        """
        self.database = database if database is not None else get_database()
        self._collection_prefix = "org_"

    def generate_collection_name(self, organization_name: str) -> str:
        """
        Generate collection name following the naming pattern org_<organization_name>.
        
        Args:
            organization_name: Name of the organization
            
        Returns:
            str: Collection name following the pattern
            
        Raises:
            ValueError: If organization name is invalid for collection naming
        """
        if not organization_name:
            raise ValueError("Organization name cannot be empty")
        
        # Sanitize organization name for MongoDB collection naming
        # MongoDB collection names cannot contain certain characters
        sanitized_name = re.sub(r'[^a-zA-Z0-9_]', '_', organization_name.lower())
        
        # Ensure it doesn't start with a number
        if sanitized_name[0].isdigit():
            sanitized_name = f"_{sanitized_name}"
        
        collection_name = f"{self._collection_prefix}{sanitized_name}"
        
        # MongoDB collection names have a 120 character limit
        if len(collection_name) > 120:
            raise ValueError(f"Generated collection name too long: {collection_name}")
        
        return collection_name

    def validate_collection_name(self, collection_name: str) -> bool:
        """
        Validate that collection name follows the expected pattern.
        
        Args:
            collection_name: Collection name to validate
            
        Returns:
            bool: True if name follows pattern, False otherwise
        """
        if not collection_name.startswith(self._collection_prefix):
            return False
        
        # Check for valid MongoDB collection name characters
        pattern = r'^org_[a-zA-Z0-9_]+$'
        return bool(re.match(pattern, collection_name))

    async def create_collection(self, organization_name: str) -> str:
        """
        Create a new MongoDB collection for an organization.
        
        Args:
            organization_name: Name of the organization
            
        Returns:
            str: Name of the created collection
            
        Raises:
            ValueError: If organization name is invalid
            CollectionInvalid: If collection already exists
        """
        collection_name = self.generate_collection_name(organization_name)
        
        try:
            # Create the collection explicitly
            await self.database.create_collection(collection_name)
            
            logger.info(f"Created collection: {collection_name} for organization: {organization_name}")
            return collection_name
            
        except CollectionInvalid as e:
            if "already exists" in str(e):
                logger.warning(f"Collection already exists: {collection_name}")
                return collection_name  # Return existing collection name
            else:
                logger.error(f"Failed to create collection {collection_name}: {e}")
                raise

    async def get_collection(self, collection_name: str) -> AsyncIOMotorCollection:
        """
        Get a reference to an existing collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            AsyncIOMotorCollection: Collection reference
            
        Raises:
            ValueError: If collection name doesn't follow pattern
        """
        if not self.validate_collection_name(collection_name):
            raise ValueError(f"Invalid collection name pattern: {collection_name}")
        
        return self.database[collection_name]

    async def collection_exists(self, collection_name: str) -> bool:
        """
        Check if a collection exists in the database.
        
        Args:
            collection_name: Name of the collection to check
            
        Returns:
            bool: True if collection exists, False otherwise
        """
        collection_names = await self.database.list_collection_names()
        return collection_name in collection_names

    async def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection from the database.
        
        Args:
            collection_name: Name of the collection to delete
            
        Returns:
            bool: True if collection was deleted, False if it didn't exist
            
        Raises:
            ValueError: If collection name doesn't follow pattern
        """
        if not self.validate_collection_name(collection_name):
            raise ValueError(f"Invalid collection name pattern: {collection_name}")
        
        if await self.collection_exists(collection_name):
            await self.database.drop_collection(collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
        else:
            logger.warning(f"Collection not found for deletion: {collection_name}")
            return False

    async def migrate_collection_data(self, source_collection_name: str, target_collection_name: str) -> int:
        """
        Migrate all data from source collection to target collection.
        
        Args:
            source_collection_name: Name of the source collection
            target_collection_name: Name of the target collection
            
        Returns:
            int: Number of documents migrated
            
        Raises:
            ValueError: If collection names don't follow pattern or source doesn't exist
        """
        # Validate collection names
        if not self.validate_collection_name(source_collection_name):
            raise ValueError(f"Invalid source collection name pattern: {source_collection_name}")
        
        if not self.validate_collection_name(target_collection_name):
            raise ValueError(f"Invalid target collection name pattern: {target_collection_name}")
        
        # Check if source collection exists
        if not await self.collection_exists(source_collection_name):
            raise ValueError(f"Source collection does not exist: {source_collection_name}")
        
        # Get collection references
        source_collection = self.database[source_collection_name]
        target_collection = self.database[target_collection_name]
        
        # Create target collection if it doesn't exist
        if not await self.collection_exists(target_collection_name):
            await self.database.create_collection(target_collection_name)
        
        # Migrate data in batches for better performance
        batch_size = 1000
        migrated_count = 0
        
        # Get all documents from source collection
        cursor = source_collection.find().batch_size(batch_size)
        
        while True:
            documents = []
            # Collect a batch of documents
            async for doc in cursor:
                documents.append(doc)
                if len(documents) >= batch_size:
                    break
            
            if documents:
                await target_collection.insert_many(documents)
                migrated_count += len(documents)
                logger.debug(f"Migrated batch of {len(documents)} documents")
            else:
                break
        
        logger.info(f"Migrated {migrated_count} documents from {source_collection_name} to {target_collection_name}")
        return migrated_count

    async def get_collection_document_count(self, collection_name: str) -> int:
        """
        Get the number of documents in a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            int: Number of documents in the collection
        """
        if not await self.collection_exists(collection_name):
            return 0
        
        collection = self.database[collection_name]
        return await collection.count_documents({})

    async def list_organization_collections(self) -> List[str]:
        """
        List all organization collections in the database.
        
        Returns:
            List[str]: List of collection names that follow the org_ pattern
        """
        all_collections = await self.database.list_collection_names()
        org_collections = [
            name for name in all_collections 
            if name.startswith(self._collection_prefix)
        ]
        
        logger.debug(f"Found {len(org_collections)} organization collections")
        return org_collections