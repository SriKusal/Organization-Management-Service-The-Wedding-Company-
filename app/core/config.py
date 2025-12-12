"""
Configuration settings for the application.
"""
import os
import secrets
from pydantic_settings import BaseSettings
from typing import Optional
from enum import Enum

class Environment(str, Enum):
    """Application environment types."""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"

class Settings(BaseSettings):
    """Application settings with comprehensive configuration management."""
    
    # Application settings
    app_name: str = "Organization Management Service"
    app_version: str = "1.0.0"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = False
    
    # Database settings
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "organization_management"
    mongodb_max_connections: int = 100
    mongodb_min_connections: int = 10
    mongodb_connection_timeout_ms: int = 5000
    mongodb_server_selection_timeout_ms: int = 5000
    
    # JWT settings
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    jwt_refresh_expiration_days: int = 7
    
    # Security settings
    bcrypt_rounds: int = 12
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8080"]
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = ["GET", "POST", "PUT", "DELETE", "OPTIONS"]
    cors_allow_headers: list[str] = ["*"]
    
    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60
    
    # Logging settings
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_file: Optional[str] = None
    
    # Health check settings
    health_check_timeout: int = 30
    
    model_config = {"env_file": ".env", "case_sensitive": False}
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Generate secure JWT secret if using default in production
        if (self.environment == Environment.PRODUCTION and 
            self.jwt_secret_key == "your-secret-key-change-in-production"):
            self.jwt_secret_key = secrets.token_urlsafe(32)
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == Environment.DEVELOPMENT
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == Environment.PRODUCTION
    
    @property
    def is_testing(self) -> bool:
        """Check if running in testing mode."""
        return self.environment == Environment.TESTING
    
    @property
    def mongodb_connection_params(self) -> dict:
        """Get MongoDB connection parameters."""
        return {
            "maxPoolSize": self.mongodb_max_connections,
            "minPoolSize": self.mongodb_min_connections,
            "connectTimeoutMS": self.mongodb_connection_timeout_ms,
            "serverSelectionTimeoutMS": self.mongodb_server_selection_timeout_ms,
        }

# Create settings instance
settings = Settings()

# Validate critical settings in production
if settings.is_production:
    if settings.jwt_secret_key == "your-secret-key-change-in-production":
        raise ValueError("JWT_SECRET_KEY must be set in production environment")
    if "localhost" in settings.mongodb_url:
        raise ValueError("MongoDB URL should not use localhost in production")
    if not settings.mongodb_url.startswith(("mongodb://", "mongodb+srv://")):
        raise ValueError("Invalid MongoDB URL format")