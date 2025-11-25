#!/bin/bash

set -e

echo "🚀 Mini Bank Deployment Script"
echo "================================"

APP_DIR="/home/$(whoami)/mini_bank/app"
LOG_FILE="$APP_DIR/app.log"

cd $APP_DIR

echo "📦 Stopping existing application..."
pkill -f "python main.py" || true
pkill -f "uvicorn" || true
sleep 2

echo "📥 Pulling latest changes..."
git pull origin prod

echo "🔧 Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt --quiet

echo "🔄 Running database migrations..."
python -c "from src.db.session import init_db; import asyncio; asyncio.run(init_db())" || true

echo "🚀 Starting application..."
nohup venv/bin/python main.py > $LOG_FILE 2>&1 &
APP_PID=$!

echo "⏳ Waiting for application to start..."
sleep 5

echo "✅ Checking application health..."
if curl -f http://localhost:8081/ > /dev/null 2>&1; then
  echo "✅ Application is running! (PID: $APP_PID)"
  echo "📋 Recent logs:"
  tail -n 20 $LOG_FILE
else
  echo "❌ Application failed to start!"
  echo "📋 Error logs:"
  tail -n 50 $LOG_FILE
  exit 1
fi

echo ""
echo "================================"
echo "✅ Deployment completed successfully!"
echo "================================"
