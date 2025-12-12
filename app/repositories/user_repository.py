"""
User repository for admin user management operations.
"""
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from motor.motor_asyncio import AsyncIOMotorDatabase, AsyncIOMotorCollection
from app.db.mongodb import get_database

logger = logging.getLogger(__name__)

class UserRepository:
    """Repository for admin user management operations in master database."""
    
    def __init__(self, database: Optional[AsyncIOMotorDatabase] = None):
        """
        Initialize repository with database connection.
        
        Args:
            database: Optional database instance, uses global if not provided
        """
        self.database = database or get_database()
        self.collection: AsyncIOMotorCollection = self.database.admin_users

    async def create_user(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new admin user record in master database.
        
        Args:
            user_data: Dictionary containing user fields including hashed password
            
        Returns:
            Dict containing the created user with _id
            
        Raises:
            DuplicateKeyError: If email already exists
            ValueError: If required fields are missing
        """
        # Validate required fields
        required_fields = ['email', 'password_hash', 'organization_id']
        for field in required_fields:
            if field not in user_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Add timestamp
        user_data['created_at'] = datetime.now(timezone.utc)
        
        try:
            result = await self.collection.insert_one(user_data)
            user_data['_id'] = result.inserted_id
            
            logger.info(f"Created admin user: {user_data['email']}")
            return user_data
            
        except DuplicateKeyError as e:
            logger.error(f"Email already exists: {user_data['email']}")
            raise DuplicateKeyError(f"Email '{user_data['email']}' already exists")

    async def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve admin user by email from master database.
        
        Args:
            email: Email address of the user to retrieve
            
        Returns:
            Dict containing user data or None if not found
        """
        user = await self.collection.find_one({'email': email})
        
        if user:
            logger.debug(f"Found user: {email}")
        else:
            logger.debug(f"User not found: {email}")
            
        return user

    async def get_user_by_id(self, user_id: ObjectId) -> Optional[Dict[str, Any]]:
        """
        Retrieve admin user by ID from master database.
        
        Args:
            user_id: ObjectId of the user
            
        Returns:
            Dict containing user data or None if not found
        """
        user = await self.collection.find_one({'_id': user_id})
        
        if user:
            logger.debug(f"Found user by ID: {user_id}")
        else:
            logger.debug(f"User not found by ID: {user_id}")
            
        return user

    async def get_user_by_organization(self, organization_id: ObjectId) -> Optional[Dict[str, Any]]:
        """
        Retrieve admin user by organization ID.
        
        Args:
            organization_id: ObjectId of the organization
            
        Returns:
            Dict containing user data or None if not found
        """
        user = await self.collection.find_one({'organization_id': organization_id})
        
        if user:
            logger.debug(f"Found user for organization: {organization_id}")
        else:
            logger.debug(f"No user found for organization: {organization_id}")
            
        return user

    async def validate_credentials(self, email: str, password_hash: str) -> Optional[Dict[str, Any]]:
        """
        Validate user credentials by checking email and password hash.
        
        Args:
            email: User's email address
            password_hash: Hashed password to validate
            
        Returns:
            Dict containing user data if credentials are valid, None otherwise
        """
        user = await self.collection.find_one({
            'email': email,
            'password_hash': password_hash
        })
        
        if user:
            logger.debug(f"Credentials validated for user: {email}")
        else:
            logger.debug(f"Invalid credentials for user: {email}")
            
        return user

    async def update_user_password(self, email: str, new_password_hash: str) -> Optional[Dict[str, Any]]:
        """
        Update user's password hash.
        
        Args:
            email: User's email address
            new_password_hash: New hashed password
            
        Returns:
            Dict containing updated user or None if not found
        """
        result = await self.collection.find_one_and_update(
            {'email': email},
            {'$set': {'password_hash': new_password_hash}},
            return_document=True  # Return updated document
        )
        
        if result:
            logger.info(f"Updated password for user: {email}")
        else:
            logger.warning(f"User not found for password update: {email}")
            
        return result

    async def delete_user(self, email: str) -> bool:
        """
        Delete admin user from master database.
        
        Args:
            email: Email of user to delete
            
        Returns:
            bool: True if user was deleted, False if not found
        """
        result = await self.collection.delete_one({'email': email})
        
        if result.deleted_count > 0:
            logger.info(f"Deleted user: {email}")
            return True
        else:
            logger.warning(f"User not found for deletion: {email}")
            return False

    async def user_exists(self, email: str) -> bool:
        """
        Check if user exists by email.
        
        Args:
            email: Email to check
            
        Returns:
            bool: True if user exists, False otherwise
        """
        count = await self.collection.count_documents({'email': email})
        return count > 0

    async def create_indexes(self) -> None:
        """Create necessary indexes for the admin_users collection."""
        # Create unique index on email
        await self.collection.create_index(
            'email', 
            unique=True,
            name='email_unique'
        )
        
        # Create index on organization_id for lookups
        await self.collection.create_index(
            'organization_id',
            name='organization_id_index'
        )
        
        logger.info("Created indexes for admin_users collection")