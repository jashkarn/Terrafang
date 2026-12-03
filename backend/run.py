"""
Entry point for the Terrafang backend server.
"""

import os
# macOS: Allow camera access from background threads
os.environ["OPENCV_AVFOUNDATION_SKIP_AUTH"] = "1"

import uvicorn
from app.config import settings

if __name__ == "__main__":
    print("=" * 60)
    print("  🐾 Terrafang — Multi-Modal Wildlife Intelligence")
    print("=" * 60)
    print(f"  Model: {settings.YOLO_MODEL_PATH}")
    print(f"  Confidence Threshold: {settings.CONFIDENCE_THRESHOLD}")
    print(f"  Host: {settings.HOST}:{settings.PORT}")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        reload_dirs=["app"] if settings.DEBUG else None,
        ws_ping_interval=30,
        ws_ping_timeout=30,
    )
