#!/bin/bash

# Waifu Empire Deployment Script
# This script deploys your waifu content empire system

set -e

echo "🎌 Starting Waifu Empire Deployment..."

# Check if Docker and Docker Compose are installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p data logs ssl models output

# Set proper permissions
chmod 755 data logs ssl models output

# Build and start services
echo "🏗️  Building Docker images..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check service health
echo "🏥 Checking service health..."
docker-compose ps

# Show logs
echo "📋 Service logs:"
docker-compose logs --tail=50

echo "✅ Deployment complete!"
echo ""
echo "🌐 Access your services:"
echo "   • Admin Dashboard: http://localhost"
echo "   • n8n Workflows: http://localhost/n8n"
echo "   • API Documentation: http://localhost/api"
echo ""
echo "🔧 Management commands:"
echo "   • View logs: docker-compose logs -f"
echo "   • Stop services: docker-compose down"
echo "   • Restart services: docker-compose restart"
echo "   • Update images: docker-compose pull && docker-compose up -d"
echo ""
echo "📊 Monitor your empire and start generating! 🎨"