#!/bin/bash
# Wildlife Detection System - Frontend Startup Script

echo "=========================================="
echo "  🐾 Wildlife Detection System - Frontend"
echo "=========================================="

cd "$(dirname "$0")/frontend"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

echo ""
echo "🚀 Starting frontend development server..."
echo "   App: http://localhost:3000"
echo ""

npm run dev
