#!/bin/bash
# Environment setup script for Organization Management Service

set -e

ENVIRONMENT=${1:-development}

echo "🔧 Setting up environment: $ENVIRONMENT"

# Copy appropriate environment file
case $ENVIRONMENT in
    "development")
        cp .env.development .env
        echo "✅ Development environment configured"
        ;;
    "testing")
        cp .env.testing .env
        echo "✅ Testing environment configured"
        ;;
    "production")
        cp .env.production .env
        echo "⚠️  Production environment configured"
        echo "⚠️  Make sure to set JWT_SECRET_KEY and MONGODB_URL environment variables!"
        ;;
    *)
        echo "❌ Unknown environment: $ENVIRONMENT"
        echo "Available environments: development, testing, production"
        exit 1
        ;;
esac

# Generate JWT secret for non-production environments
if [ "$ENVIRONMENT" != "production" ]; then
    JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    sed -i.bak "s/JWT_SECRET_KEY=.*/JWT_SECRET_KEY=$JWT_SECRET/" .env
    rm .env.bak 2>/dev/null || true
    echo "✅ Generated JWT secret key for $ENVIRONMENT"
fi

echo "🎉 Environment setup completed!"
echo "Current configuration in .env file"