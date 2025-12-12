# Organization Management Service

A production-ready multi-tenant backend system for organization management with dynamic MongoDB collections, built with FastAPI and featuring comprehensive authentication, data isolation, and automated deployment capabilities.

## 🚀 Overview

The Organization Management Service is a FastAPI-based backend system implementing a multi-tenant architecture using MongoDB. The system maintains a master database for global metadata while dynamically creating dedicated collections for each organization, ensuring complete data isolation between tenants while providing centralized management capabilities.

### Key Features

- **Multi-tenant Architecture**: Complete data isolation between organizations
- **Dynamic Collection Management**: Automatic MongoDB collection creation per organization
- **Secure Authentication**: JWT-based authentication with bcrypt password hashing
- **RESTful API**: Comprehensive REST endpoints with OpenAPI documentation
- **Production Ready**: Docker containerization, health checks, and monitoring
- **Property-Based Testing**: Comprehensive test coverage with Hypothesis
- **Environment Management**: Multiple environment configurations (dev, test, prod)

## 🏗️ Architecture

The system follows a layered architecture pattern:

```
┌─────────────────────────────────────────┐
│              API Layer                  │
│         (FastAPI Routes)                │
├─────────────────────────────────────────┤
│            Service Layer                │
│    (Business Logic & Validation)        │
├─────────────────────────────────────────┤
│           Repository Layer              │
│      (Data Access & MongoDB)            │
├─────────────────────────────────────────┤
│            Database Layer               │
│  Master DB + Dynamic Collections       │
└─────────────────────────────────────────┘
```

### Key Architectural Decisions

1. **Single Database, Multiple Collections**: Uses one MongoDB database with a master collection for metadata and dynamic collections per organization
2. **Repository Pattern**: Abstracts data access logic for better testability and maintainability
3. **JWT-based Authentication**: Stateless authentication suitable for REST APIs
4. **Dependency Injection**: FastAPI's built-in DI for clean separation of concerns

## 📁 Project Structure

```
app/
├── __init__.py
├── main.py                    # FastAPI application entry point
├── api/                       # API endpoints
│   ├── __init__.py
│   ├── organization.py        # Organization management endpoints
│   └── auth.py               # Authentication endpoints
├── core/                     # Core configuration
│   ├── __init__.py
│   ├── config.py             # Application settings
│   ├── exceptions.py         # Custom exceptions
│   └── error_handlers.py     # Global error handlers
├── db/                       # Database layer
│   ├── __init__.py
│   └── mongodb.py            # MongoDB connection management
├── middleware/               # Custom middleware
│   ├── __init__.py
│   └── auth_middleware.py    # JWT authentication middleware
├── models/                   # Data models
│   ├── __init__.py
│   ├── documents.py          # MongoDB document models
│   ├── requests.py           # API request models
│   └── responses.py          # API response models
├── services/                 # Business logic layer
│   ├── __init__.py
│   ├── organization_service.py # Organization business logic
│   ├── auth_service.py       # Authentication logic
│   ├── jwt_service.py        # JWT token management
│   ├── password_service.py   # Password hashing utilities
│   └── validation_service.py # Input validation
└── repositories/             # Data access layer
    ├── __init__.py
    ├── organization_repository.py # Organization data access
    ├── user_repository.py    # User data access
    └── collection_manager.py # Dynamic collection management
tests/                        # Test files
├── __init__.py
├── conftest.py              # Test configuration
├── test_main.py             # Basic API tests
└── test_organization_properties.py # Property-based tests
scripts/                     # Deployment scripts
├── deploy.sh               # Production deployment script
└── setup-env.sh           # Environment setup script
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- MongoDB 4.4+
- Docker (optional, for containerized deployment)

### Local Development Setup

1. **Clone and setup environment:**
```bash
git clone <repository-url>
cd organization-management-service
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Setup environment configuration:**
```bash
# For development
./scripts/setup-env.sh development

# Or manually copy
cp .env.development .env
```

4. **Start MongoDB:**
```bash
# Using Docker
docker run -d -p 27017:27017 --name mongodb mongo:7.0

# Or use local MongoDB installation
mongod --dbpath /path/to/data
```

5. **Run the application:**
```bash
# Using the production-ready runner
python run_server.py

# Or directly with uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

6. **Verify installation:**
```bash
curl http://localhost:8000/health
```


## 📚 API Documentation

### Base URLs
- **Development**: http://localhost:8000
- **Production**: Configure according to your deployment

### Core Endpoints

#### System Endpoints
- `GET /` - Service information and status
- `GET /health` - Comprehensive health check with database status
- `GET /metrics` - Basic metrics for monitoring
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

#### Organization Management
- `POST /org/create` - Create new organization with admin user
- `GET /org/get` - Retrieve organization details by name
- `PUT /org/update` - Update organization details (requires authentication)
- `DELETE /org/delete` - Delete organization and all associated data (requires authentication)

#### Authentication
- `POST /admin/login` - Admin user login with email/password

### API Models

#### CreateOrgRequest
```json
{
  "organization_name": "string (1-100 chars, unique)",
  "admin_email": "string (valid email format)",
  "admin_password": "string (min 8 chars)"
}
```

#### CreateOrgResponse
```json
{
  "success": true,
  "message": "Organization created successfully",
  "organization": {
    "organization_name": "string",
    "collection_name": "org_<organization_name>",
    "admin_user_id": "string",
    "created_at": "2023-12-13T00:00:00Z",
    "updated_at": "2023-12-13T00:00:00Z"
  }
}
```

#### LoginRequest
```json
{
  "email": "admin@example.com",
  "password": "securepassword"
}
```

#### LoginResponse
```json
{
  "success": true,
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "organization_name": "MyOrganization"
}
```

#### Error Response
```json
{
  "success": false,
  "error": "ORGANIZATION_NOT_FOUND",
  "message": "Organization not found",
  "details": {}
}
```

### Authentication

Protected endpoints require JWT authentication:

```bash
# Login to get token
curl -X POST http://localhost:8000/admin/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "password"}'

# Use token in subsequent requests
curl -X PUT http://localhost:8000/org/update \
  -H "Authorization: Bearer <your-jwt-token>" \
  -H "Content-Type: application/json" \
  -d '{"current_organization_name": "OldName", "new_organization_name": "NewName"}'
```

## 🔧 Configuration

### Environment Variables

The service supports multiple environment configurations:

#### Application Settings
- `APP_NAME`: Service name (default: "Organization Management Service")
- `APP_VERSION`: Service version (default: "1.0.0")
- `ENVIRONMENT`: Environment type (development/testing/production)
- `DEBUG`: Enable debug mode (default: false)

#### Server Settings
- `HOST`: Server host (default: "0.0.0.0")
- `PORT`: Server port (default: 8000)
- `RELOAD`: Enable auto-reload for development (default: false)

#### Database Settings
- `MONGODB_URL`: MongoDB connection string
- `DATABASE_NAME`: Database name
- `MONGODB_MAX_CONNECTIONS`: Maximum connection pool size (default: 100)
- `MONGODB_MIN_CONNECTIONS`: Minimum connection pool size (default: 10)

#### Security Settings
- `JWT_SECRET_KEY`: Secret key for JWT token signing (REQUIRED in production)
- `JWT_ALGORITHM`: JWT algorithm (default: "HS256")
- `JWT_EXPIRATION_HOURS`: Token expiration time (default: 24)
- `BCRYPT_ROUNDS`: Password hashing rounds (default: 12)

#### CORS Settings
- `CORS_ORIGINS`: Allowed origins for CORS
- `CORS_ALLOW_CREDENTIALS`: Allow credentials in CORS requests
- `CORS_ALLOW_METHODS`: Allowed HTTP methods
- `CORS_ALLOW_HEADERS`: Allowed headers

### Environment Files

- `.env.development` - Development configuration
- `.env.testing` - Testing configuration  
- `.env.production` - Production configuration
- `.env` - Active configuration (created by setup script)

## 🧪 Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run property-based tests only
pytest tests/test_organization_properties.py

# Run with verbose output
pytest -v
```

### Test Types

1. **Unit Tests**: Test individual components and functions
2. **Integration Tests**: Test API endpoints and database interactions
3. **Property-Based Tests**: Test system properties with generated data using Hypothesis

### Property-Based Testing

The service includes comprehensive property-based tests that verify:

- Organization name uniqueness across all operations
- Collection creation follows naming patterns
- Data migration preserves all information
- Secure password storage and validation
- JWT token content and validation
- API response completeness and format
- Authorization and authentication flows


### Health Monitoring

The service provides comprehensive health checks:

```bash
# Basic health check
curl http://localhost:8000/health

# Detailed metrics
curl http://localhost:8000/metrics
```

Health check response includes:
- Service status and version
- Database connectivity status
- Environment information
- Detailed component health status

## 🔒 Security Features

### Authentication & Authorization
- **JWT-based authentication** with configurable expiration
- **bcrypt password hashing** with configurable rounds
- **Role-based access control** (admin users per organization)
- **Token validation middleware** for protected endpoints

### Data Security
- **Complete data isolation** between organizations
- **Input validation** and sanitization
- **SQL injection prevention** (NoSQL injection for MongoDB)
- **CORS configuration** for cross-origin requests
- **Trusted host middleware** for production

### Production Security
- **Environment-based configuration** validation
- **Secure defaults** for production deployment
- **Health check endpoints** without sensitive information
- **Error handling** without information disclosure

## 🏗️ How It Works

### Multi-Tenant Architecture

1. **Organization Creation:**
   - Validates organization name uniqueness
   - Creates dedicated MongoDB collection (`org_<name>`)
   - Creates admin user with hashed password
   - Stores metadata in master database

2. **Data Isolation:**
   - Each organization gets its own MongoDB collection
   - Admin users can only access their organization's data
   - JWT tokens contain organization context

3. **Dynamic Collection Management:**
   - Collections created/deleted automatically
   - Data migration for organization name changes
   - Cleanup on organization deletion

### Authentication Flow

1. **Admin Registration:** Created during organization setup
2. **Login:** Email/password validation against hashed passwords
3. **Token Generation:** JWT with admin and organization identifiers
4. **Request Authorization:** Token validation on protected endpoints
5. **Organization Context:** Automatic organization scoping

### Database Schema

#### Master Database Collections

**organizations:**
```json
{
  "_id": "ObjectId",
  "organization_name": "string (unique)",
  "collection_name": "org_<name>",
  "admin_user_id": "ObjectId",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**admin_users:**
```json
{
  "_id": "ObjectId", 
  "email": "string (unique)",
  "password_hash": "string (bcrypt)",
  "organization_id": "ObjectId",
  "created_at": "datetime"
}
```

**Dynamic Collections:**
Each organization gets a collection named `org_<organization_name>` for storing organization-specific data.
