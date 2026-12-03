#!/bin/bash
# Wildlife Detection System - Backend Startup Script

echo "=========================================="
echo "  🐾 Wildlife Detection System - Backend"
echo "=========================================="

cd "$(dirname "$0")/backend"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "📦 Installing dependencies..."
    pip install --upgrade pip --quiet
    pip install -r requirements.txt --quiet
else
    source venv/bin/activate
    # Quick check if key packages are installed
    if ! python -c "import uvicorn" 2>/dev/null; then
        echo "📦 Installing dependencies..."
        pip install -r requirements.txt --quiet
    fi
fi

# Copy .env if not exists
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env from template..."
    cp .env.example .env
    echo "   ⚠️  Please edit .env with your API keys!"
fi

echo ""
echo "🚀 Starting backend server..."
echo "   API: http://localhost:8000"
echo "   Docs: http://localhost:8000/docs"
echo ""

python run.py
