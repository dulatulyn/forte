#!/bin/bash

set -e

echo "🐳 Starting Mini Bank with Docker Compose..."

if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please copy .env.example to .env and configure it:"
    echo "  cp .env.example .env"
    echo "  nano .env"
    exit 1
fi

echo "📦 Building containers..."
docker compose build

echo "🚀 Starting services..."
docker compose up -d

echo "⏳ Waiting for services to be healthy..."
sleep 10

echo "✅ Checking container status..."
docker compose ps

echo ""
echo "🔍 Checking application health..."
if curl -f http://localhost:8081/ > /dev/null 2>&1; then
    echo "✅ Application is running!"
    echo ""
    echo "📋 Available endpoints:"
    echo "  - API: http://localhost:8081/"
    echo "  - Docs: http://localhost:8081/docs"
    echo "  - PostgreSQL: localhost:5432"
    echo ""
    echo "📝 View logs:"
    echo "  docker compose logs -f"
    echo ""
    echo "🛑 Stop services:"
    echo "  docker compose down"
else
    echo "❌ Application failed to start!"
    echo ""
    echo "📋 Container logs:"
    docker compose logs
    exit 1
fi
