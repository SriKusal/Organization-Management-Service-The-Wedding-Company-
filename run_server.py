#!/usr/bin/env python3
"""
Production-ready script to run the Organization Management Service with proper configuration.
"""
import uvicorn
import logging
from app.core.config import settings

def main():
    """Run the FastAPI server with configuration from settings."""
    
    # Configure uvicorn logging
    log_config = uvicorn.config.LOGGING_CONFIG
    log_config["formatters"]["default"]["fmt"] = settings.log_format
    log_config["formatters"]["access"]["fmt"] = settings.log_format
    
    # Run the server
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
        log_config=log_config,
        access_log=True,
        server_header=False,  # Don't expose server info
        date_header=False,    # Don't expose date header
    )

if __name__ == "__main__":
    main()