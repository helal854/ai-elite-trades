#!/bin/bash

# ============================================
# AI Elite Trades Platform - Deployment Script
# ============================================
# This script deploys the platform to DigitalOcean
# Usage: ./deploy.sh
# ============================================

set -e

echo "🚀 AI Elite Trades Platform - Deployment Script"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${RED}❌ Error: .env file not found${NC}"
    echo "Please copy .env.production.example to .env and configure it"
    exit 1
fi

echo -e "${GREEN}✅ Environment file found${NC}"

# Stop existing containers
echo ""
echo "🛑 Stopping existing containers..."
docker-compose down || true

# Pull latest images
echo ""
echo "📥 Pulling latest images..."
docker-compose pull || true

# Build images
echo ""
echo "🔨 Building Docker images..."
docker-compose build --no-cache

# Start services
echo ""
echo "🚀 Starting services..."
docker-compose up -d

# Wait for database to be ready
echo ""
echo "⏳ Waiting for database to be ready..."
sleep 10

# Run database migrations
echo ""
echo "📊 Running database migrations..."
docker-compose exec -T api alembic upgrade head

# Run seed data (only on first deployment)
if [ "$1" == "--seed" ]; then
    echo ""
    echo "🌱 Running seed data..."
    docker-compose exec -T api python seed.py
fi

# Check service health
echo ""
echo "🏥 Checking service health..."
sleep 5

# Check if services are running
services=("postgres" "redis" "api" "celery_worker" "celery_beat" "frontend" "nginx")
all_healthy=true

for service in "${services[@]}"; do
    if docker-compose ps | grep -q "$service.*Up"; then
        echo -e "${GREEN}✅ $service is running${NC}"
    else
        echo -e "${RED}❌ $service is not running${NC}"
        all_healthy=false
    fi
done

echo ""
if [ "$all_healthy" = true ]; then
    echo -e "${GREEN}🎉 Deployment successful!${NC}"
    echo ""
    echo "📝 Next steps:"
    echo "1. Access the admin dashboard at: https://$(grep DOMAIN .env | cut -d '=' -f2)"
    echo "2. Default admin credentials: admin@elitetrades.com / admin123"
    echo "3. Change the default password immediately"
    echo "4. Monitor logs with: docker-compose logs -f"
else
    echo -e "${RED}❌ Deployment failed. Check logs with: docker-compose logs${NC}"
    exit 1
fi
