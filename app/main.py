"""
FastAPI application entry point for Organization Management Service.
"""
import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pymongo.errors import (
    ConnectionFailure, 
    ServerSelectionTimeoutError, 
    DuplicateKeyError,
    PyMongoError
)
from pydantic import ValidationError as PydanticValidationError

from app.api import organization, auth
from app.core.config import settings
from app.db.mongodb import connect_to_mongo, close_mongo_connection, db
from app.core.exceptions import OrganizationServiceException
from app.core.error_handlers import (
    organization_service_exception_handler,
    database_connection_exception_handler,
    database_timeout_exception_handler,
    duplicate_key_exception_handler,
    pymongo_exception_handler,
    pydantic_validation_exception_handler,
    http_exception_handler,
    general_exception_handler
)

def setup_logging():
    """Configure application logging."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper()),
        format=settings.log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            *([logging.FileHandler(settings.log_file)] if settings.log_file else [])
        ]
    )
    
    # Set specific logger levels
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("motor").setLevel(logging.WARNING)
    logging.getLogger("pymongo").setLevel(logging.WARNING)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifespan events with comprehensive startup and shutdown.
    """
    logger = logging.getLogger(__name__)
    
    # Startup sequence
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")
    
    try:
        # Initialize database connection
        logger.info("Connecting to MongoDB...")
        await connect_to_mongo()
        
        # Verify database health
        if await db.health_check():
            logger.info("Database connection verified")
        else:
            logger.error("Database health check failed")
            raise ConnectionFailure("Database health check failed")
        
        # Create indexes if needed (for production readiness)
        await create_database_indexes()
        
        logger.info("Application startup completed successfully")
        
    except Exception as e:
        logger.error(f"Application startup failed: {e}")
        raise
    
    yield
    
    # Shutdown sequence
    logger.info("Shutting down application...")
    try:
        await close_mongo_connection()
        logger.info("Database connection closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")
    
    logger.info("Application shutdown completed")

async def create_database_indexes():
    """Create necessary database indexes for optimal performance."""
    logger = logging.getLogger(__name__)
    
    try:
        database = db.get_database()
        
        # Create indexes for organizations collection
        organizations_collection = database.organizations
        await organizations_collection.create_index("organization_name", unique=True)
        await organizations_collection.create_index("collection_name", unique=True)
        
        # Create indexes for admin_users collection
        admin_users_collection = database.admin_users
        await admin_users_collection.create_index("email", unique=True)
        await admin_users_collection.create_index("organization_id")
        
        logger.info("Database indexes created successfully")
        
    except Exception as e:
        logger.warning(f"Failed to create database indexes: {e}")
        # Don't fail startup for index creation issues

# Setup logging before creating the app
setup_logging()

def create_application() -> FastAPI:
    """
    Create and configure FastAPI application with all middleware and settings.
    """
    # Create FastAPI app with configuration from settings
    application = FastAPI(
        title=settings.app_name,
        description="Multi-tenant backend system for organization management with dynamic collections",
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
    )
    
    # Add security middleware
    if not settings.is_development:
        application.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["*"] if settings.is_development else ["yourdomain.com", "*.yourdomain.com"]
        )
    
    # Add CORS middleware
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )
    
    return application

# Create the FastAPI application
app = create_application()

# Register error handlers
app.add_exception_handler(OrganizationServiceException, organization_service_exception_handler)
app.add_exception_handler(ConnectionFailure, database_connection_exception_handler)
app.add_exception_handler(ServerSelectionTimeoutError, database_timeout_exception_handler)
app.add_exception_handler(DuplicateKeyError, duplicate_key_exception_handler)
app.add_exception_handler(PyMongoError, pymongo_exception_handler)
app.add_exception_handler(PydanticValidationError, pydantic_validation_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Include routers
app.include_router(organization.router, prefix="/org", tags=["organizations"])
app.include_router(auth.router, prefix="/admin", tags=["authentication"])

@app.get("/")
async def root():
    """Root endpoint with basic service information."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """
    Comprehensive health check endpoint for monitoring and load balancers.
    """
    health_status = {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "checks": {}
    }
    
    # Check database connectivity
    try:
        db_healthy = await db.health_check()
        health_status["checks"]["database"] = {
            "status": "healthy" if db_healthy else "unhealthy",
            "message": "MongoDB connection is working" if db_healthy else "MongoDB connection failed"
        }
        
        if not db_healthy:
            health_status["status"] = "unhealthy"
            
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "message": f"Database check failed: {str(e)}"
        }
    
    return health_status

@app.get("/metrics")
async def metrics():
    """
    Basic metrics endpoint for monitoring (can be extended with Prometheus metrics).
    """
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "uptime": "Available via health check",
        "database_status": "healthy" if await db.health_check() else "unhealthy"
    }