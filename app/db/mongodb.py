"""
MongoDB connection management with connection pooling and error handling.
"""
import asyncio
import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from app.core.config import settings
from typing import Optional

logger = logging.getLogger(__name__)

class MongoDB:
    """MongoDB connection manager with connection pooling and error handling."""
    
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None
        self.database: Optional[AsyncIOMotorDatabase] = None
        self._connection_retries = 3
        self._retry_delay = 1.0

    async def connect(self) -> None:
        """
        Create database connection with connection pooling and retry logic.
        
        Raises:
            ConnectionFailure: If unable to connect after retries
        """
        for attempt in range(self._connection_retries):
            try:
                # Create client with connection pooling configuration from settings
                self.client = AsyncIOMotorClient(
                    settings.mongodb_url,
                    **settings.mongodb_connection_params,
                    maxIdleTimeMS=30000,  # Close connections after 30s idle
                    socketTimeoutMS=20000,   # 20s timeout for socket operations
                )
                
                # Test the connection
                await self.client.admin.command('ping')
                
                # Get database instance
                self.database = self.client[settings.database_name]
                
                logger.info(f"Connected to MongoDB at {settings.mongodb_url}")
                return
                
            except (ConnectionFailure, ServerSelectionTimeoutError) as e:
                logger.warning(f"Connection attempt {attempt + 1} failed: {e}")
                if attempt < self._connection_retries - 1:
                    await asyncio.sleep(self._retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"Failed to connect to MongoDB after {self._connection_retries} attempts")
                    raise ConnectionFailure(f"Unable to connect to MongoDB: {e}")

    async def disconnect(self) -> None:
        """Close database connection and cleanup resources."""
        if self.client is not None:
            self.client.close()
            self.client = None
            self.database = None
            logger.info("Disconnected from MongoDB")

    def get_database(self) -> AsyncIOMotorDatabase:
        """
        Get database instance.
        
        Returns:
            AsyncIOMotorDatabase: The database instance
            
        Raises:
            RuntimeError: If not connected to database
        """
        if self.database is None:
            raise RuntimeError("Not connected to MongoDB. Call connect() first.")
        return self.database

    async def health_check(self) -> bool:
        """
        Check if database connection is healthy.
        
        Returns:
            bool: True if connection is healthy, False otherwise
        """
        try:
            if self.client is None:
                return False
            await self.client.admin.command('ping')
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

# Global database instance
db = MongoDB()

# Convenience functions for backward compatibility
async def connect_to_mongo():
    """Create database connection."""
    await db.connect()

async def close_mongo_connection():
    """Close database connection."""
    await db.disconnect()

def get_database():
    """Get database instance."""
    return db.get_database()