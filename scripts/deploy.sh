#!/bin/bash
# Deployment script for Organization Management Service

set -e  # Exit on any error

# Configuration
SERVICE_NAME="organization-management-service"
DOCKER_IMAGE="$SERVICE_NAME:latest"
ENVIRONMENT=${ENVIRONMENT:-production}

echo "🚀 Starting deployment of $SERVICE_NAME"
echo "Environment: $ENVIRONMENT"

# Check if required environment variables are set
if [ "$ENVIRONMENT" = "production" ]; then
    if [ -z "$JWT_SECRET_KEY" ]; then
        echo "❌ Error: JWT_SECRET_KEY must be set for production deployment"
        exit 1
    fi
    
    if [ -z "$MONGODB_URL" ]; then
        echo "❌ Error: MONGODB_URL must be set for production deployment"
        exit 1
    fi
fi

# Build Docker image
echo "🔨 Building Docker image..."
docker build -t $DOCKER_IMAGE .

# Stop existing containers
echo "🛑 Stopping existing containers..."
docker-compose down || true

# Start services
echo "🚀 Starting services..."
if [ "$ENVIRONMENT" = "development" ]; then
    docker-compose --profile dev up -d
else
    docker-compose up -d
fi

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
sleep 10

# Check health
echo "🏥 Checking service health..."
for i in {1..30}; do
    if curl -f http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ Service is healthy!"
        break
    fi
    
    if [ $i -eq 30 ]; then
        echo "❌ Service health check failed after 30 attempts"
        docker-compose logs organization-service
        exit 1
    fi
    
    echo "Attempt $i/30: Service not ready yet, waiting..."
    sleep 2
done

echo "🎉 Deployment completed successfully!"
echo "Service is running at: http://localhost:8000"
echo "Health check: http://localhost:8000/health"
echo "API docs: http://localhost:8000/docs"