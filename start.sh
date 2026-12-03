#!/bin/bash
# Wildlife Detection System - Full Stack Startup

echo "=========================================="
echo "  🐾 AI Wildlife Detection System"
echo "  Full Stack Startup"
echo "=========================================="
echo ""

# Start backend in background
echo "🔧 Starting Backend..."
cd "$(dirname "$0")"
bash start_backend.sh &
BACKEND_PID=$!

# Wait for backend to initialize
sleep 5

# Start frontend
echo ""
echo "🎨 Starting Frontend..."
bash start_frontend.sh &
FRONTEND_PID=$!

echo ""
echo "=========================================="
echo "  ✅ System Running!"
echo "  Frontend: http://localhost:3000"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo "=========================================="
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for both processes
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait
