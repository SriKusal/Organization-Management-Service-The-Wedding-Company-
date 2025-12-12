#!/usr/bin/env python3
"""
Validation script to check if all dependencies are properly installed.
"""

def validate_imports():
    """Validate that all required modules can be imported."""
    try:
        # Core FastAPI imports
        import fastapi
        import uvicorn
        print("✓ FastAPI and Uvicorn imported successfully")
        
        # Database imports
        import motor
        import pymongo
        print("✓ MongoDB drivers imported successfully")
        
        # Authentication imports
        import jose
        import passlib
        print("✓ Authentication libraries imported successfully")
        
        # Configuration imports
        import pydantic
        import pydantic_settings
        print("✓ Pydantic and settings imported successfully")
        
        # Testing imports
        import pytest
        import hypothesis
        import httpx
        print("✓ Testing libraries imported successfully")
        
        # Development tools
        import black
        import flake8
        print("✓ Development tools imported successfully")
        
        # Application imports
        from app.main import app
        from app.core.config import settings
        from app.db.mongodb import get_database
        print("✓ Application modules imported successfully")
        
        print("\n🎉 All dependencies are properly installed!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def validate_configuration():
    """Validate application configuration."""
    try:
        from app.core.config import settings
        
        print(f"\n📋 Configuration:")
        print(f"  Database: {settings.database_name}")
        print(f"  MongoDB URL: {settings.mongodb_url}")
        print(f"  JWT Algorithm: {settings.jwt_algorithm}")
        print(f"  Bcrypt Rounds: {settings.bcrypt_rounds}")
        
        return True
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        return False

if __name__ == "__main__":
    print("🔍 Validating Organization Management Service setup...\n")
    
    imports_ok = validate_imports()
    config_ok = validate_configuration()
    
    if imports_ok and config_ok:
        print("\n✅ Setup validation completed successfully!")
        print("\n🚀 You can now start the server with:")
        print("   python run_server.py")
        print("\n🧪 Or run tests with:")
        print("   pytest")
    else:
        print("\n❌ Setup validation failed!")
        exit(1)