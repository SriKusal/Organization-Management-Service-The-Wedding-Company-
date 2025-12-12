"""
MongoDB document models using Motor (async MongoDB driver).
"""
from datetime import datetime
from typing import Optional, Any
from bson import ObjectId
from pydantic import BaseModel, Field, ConfigDict, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import core_schema


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic models."""
    
    @classmethod
    def __get_pydantic_core_schema__(
        cls, source_type: Any, handler: GetJsonSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.union_schema([
            core_schema.is_instance_schema(ObjectId),
            core_schema.chain_schema([
                core_schema.str_schema(),
                core_schema.no_info_plain_validator_function(cls.validate),
            ])
        ])

    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return v
        if isinstance(v, str) and ObjectId.is_valid(v):
            return ObjectId(v)
        raise ValueError("Invalid ObjectId")

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: core_schema.CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return {"type": "string", "format": "objectid"}


class Organization(BaseModel):
    """MongoDB document model for organizations in the master database."""
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    organization_name: str = Field(
        ...,
        description="Unique name of the organization"
    )
    collection_name: str = Field(
        ...,
        description="MongoDB collection name for this organization (org_<name>)"
    )
    admin_user_id: PyObjectId = Field(
        ...,
        description="Reference to the admin user ObjectId"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the organization was created"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the organization was last updated"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str},
        json_schema_extra={
            "example": {
                "organization_name": "acme_corp",
                "collection_name": "org_acme_corp",
                "admin_user_id": "507f1f77bcf86cd799439011",
                "created_at": "2023-01-01T00:00:00Z",
                "updated_at": "2023-01-01T00:00:00Z"
            }
        }
    )

    @staticmethod
    def generate_collection_name(org_name: str) -> str:
        """Generate MongoDB collection name from organization name."""
        # Convert to lowercase and replace spaces/special chars with underscores
        clean_name = org_name.lower().replace(" ", "_").replace("-", "_")
        # Remove any characters that aren't alphanumeric or underscore
        clean_name = "".join(c for c in clean_name if c.isalnum() or c == "_")
        return f"org_{clean_name}"


class AdminUser(BaseModel):
    """MongoDB document model for admin users in the master database."""
    
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    email: str = Field(
        ...,
        description="Unique email address for the admin user"
    )
    password_hash: str = Field(
        ...,
        description="Bcrypt hashed password"
    )
    organization_id: PyObjectId = Field(
        ...,
        description="Reference to the organization ObjectId"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when the admin user was created"
    )

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str},
        json_schema_extra={
            "example": {
                "email": "admin@acme.com",
                "password_hash": "$2b$12$...",
                "organization_id": "507f1f77bcf86cd799439012",
                "created_at": "2023-01-01T00:00:00Z"
            }
        }
    )


class DatabaseIndexes:
    """Database indexes configuration for optimal performance."""
    
    @staticmethod
    def get_organization_indexes():
        """Get indexes for the organizations collection."""
        return [
            # Unique index on organization_name for uniqueness constraint
            {"keys": [("organization_name", 1)], "unique": True},
            # Index on collection_name for lookups
            {"keys": [("collection_name", 1)]},
            # Index on admin_user_id for joins
            {"keys": [("admin_user_id", 1)]},
            # Compound index for queries by name and admin
            {"keys": [("organization_name", 1), ("admin_user_id", 1)]}
        ]
    
    @staticmethod
    def get_admin_user_indexes():
        """Get indexes for the admin_users collection."""
        return [
            # Unique index on email for uniqueness constraint
            {"keys": [("email", 1)], "unique": True},
            # Index on organization_id for lookups
            {"keys": [("organization_id", 1)]},
            # Compound index for authentication queries
            {"keys": [("email", 1), ("organization_id", 1)]}
        ]