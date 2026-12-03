"""
FastAPI Application - Wildlife Detection System
Main application with REST API routes and WebSocket support.
"""

import os
import uuid
import time
import json
import base64
import asyncio
import queue
import threading
import cv2
import numpy as np
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from .config import settings
from .detection import detector, Detection
from .alerts import alert_system
from .chatbot import chatbot
from .audio_detection import audio_detector
from .clip_classifier import clip_classifier
from .database import db, engine, Base

# ==================== App Setup ====================

app = FastAPI(
    title="Terrafang API",
    description="Multi-Modal Wildlife Intelligence — Vision + Audio + Fire/Smoke + Predictive Alerts",
    version="2.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploaded content
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(f"{settings.UPLOAD_DIR}/frames", exist_ok=True)
os.makedirs(f"{settings.UPLOAD_DIR}/detections", exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")


# ==================== Startup/Shutdown ====================

@app.on_event("startup")
async def startup():
    """Initialize database and load model on startup."""
    await db.init_db()
    # Pre-load YOLO model in background
    asyncio.create_task(asyncio.to_thread(detector.load_model))
    print("[APP] Terrafang started")


# ==================== Request/Response Models ====================

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"
    species_context: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    ai_powered: bool
    session_id: str


class AlertConfigRequest(BaseModel):
    recipients: list = []
    channels: list = ["sms", "whatsapp"]


class VideoProcessRequest(BaseModel):
    frame_skip: int = 5
    send_alerts: bool = True


# ==================== WebSocket Manager ====================

class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        self.active_connections: dict = {}  # video_id -> list of websockets

    async def connect(self, websocket: WebSocket, video_id: str):
        await websocket.accept()
        if video_id not in self.active_connections:
            self.active_connections[video_id] = []
        self.active_connections[video_id].append(websocket)

    def disconnect(self, websocket: WebSocket, video_id: str):
        if video_id in self.active_connections:
            self.active_connections[video_id].remove(websocket)
            if not self.active_connections[video_id]:
                del self.active_connections[video_id]

    async def send_update(self, video_id: str, data: dict):
        if video_id in self.active_connections:
            for connection in self.active_connections[video_id]:
                try:
                    await connection.send_json(data)
                except Exception:
                    pass

    async def broadcast(self, data: dict):
        for video_id, connections in self.active_connections.items():
            for connection in connections:
                try:
                    await connection.send_json(data)
                except Exception:
                    pass


ws_manager = ConnectionManager()

# Track processing status
processing_tasks: dict = {}  # video_id -> status
processing_stop_events: dict = {}  # video_id -> threading.Event


# ==================== API Routes ====================

# ---------- Health & Info ----------

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Terrafang",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "detector": "loaded" if detector._loaded else "ready",
            "alerts": "enabled" if alert_system.is_enabled else "simulated",
            "chatbot": "ai_powered" if chatbot.is_ai_enabled else "local_knowledge",
        },
    }


@app.get("/api/system-info")
async def system_info():
    """Get system configuration info."""
    model_info = detector.get_model_info() if detector._loaded else {}
    return {
        "model": "MegaDetector V5A + YOLOv8x",
        "confidence_threshold": settings.CONFIDENCE_THRESHOLD,
        "alerts_enabled": alert_system.is_enabled,
        "chatbot_ai_enabled": chatbot.is_ai_enabled,
        "max_file_size_mb": settings.MAX_FILE_SIZE // (1024 * 1024),
        "supported_formats": ["mp4", "avi", "mov", "mkv", "webm", "flv"],
        "detection_mode": model_info.get("mode", "Loading..."),
        "megadetector_available": model_info.get("megadetector", {}).get("available", False),
        "yolo_available": model_info.get("yolo", {}).get("available", False),
    }


# ---------- Video Upload & Processing ----------

@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)):
    """Upload a video file for processing."""
    # Validate file type
    allowed_extensions = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv"}
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file_ext}. Allowed: {', '.join(allowed_extensions)}",
        )

    # Generate unique video ID
    video_id = str(uuid.uuid4())[:12]
    save_path = os.path.join(settings.UPLOAD_DIR, f"{video_id}{file_ext}")

    # Save file
    try:
        content = await file.read()
        if len(content) > settings.MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="File too large")

        with open(save_path, "wb") as f:
            f.write(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Get video info
    video_info = detector.get_video_info(save_path)

    # Create database record
    await db.create_video_session(
        video_id=video_id,
        filename=file.filename,
        file_path=save_path,
        duration_seconds=video_info.get("duration_seconds", 0),
        total_frames=video_info.get("total_frames", 0),
        fps=video_info.get("fps", 0),
        width=video_info.get("width", 0),
        height=video_info.get("height", 0),
    )

    return {
        "video_id": video_id,
        "filename": file.filename,
        "file_size_mb": round(len(content) / (1024 * 1024), 2),
        "video_info": video_info,
        "status": "uploaded",
        "message": "Video uploaded successfully. Use /api/process/{video_id} to start detection.",
    }


@app.post("/api/process/{video_id}")
async def start_processing(video_id: str, config: VideoProcessRequest = VideoProcessRequest()):
    """Start processing a video for wildlife detection."""
    # Get video session
    session = await db.get_video_session(video_id)
    if not session:
        raise HTTPException(status_code=404, detail="Video not found")

    if video_id in processing_tasks and processing_tasks[video_id] == "processing":
        raise HTTPException(status_code=409, detail="Video is already being processed")

    # Start processing in background
    # Create stop event for this video
    stop_event = threading.Event()
    processing_stop_events[video_id] = stop_event

    processing_tasks[video_id] = "processing"
    asyncio.create_task(
        _process_video_task(video_id, session.file_path, config.frame_skip, config.send_alerts)
    )

    return {
        "video_id": video_id,
        "status": "processing",
        "message": "Detection started. Connect to WebSocket for real-time updates.",
        "websocket_url": f"/ws/detection/{video_id}",
    }


@app.post("/api/process/{video_id}/stop")
async def stop_processing(video_id: str):
    """Stop video processing."""
    if video_id not in processing_tasks or processing_tasks[video_id] != "processing":
        raise HTTPException(status_code=400, detail="Video is not being processed")

    # Signal the detection thread to stop
    if video_id in processing_stop_events:
        processing_stop_events[video_id].set()

    processing_tasks[video_id] = "stopped"

    return {
        "video_id": video_id,
        "status": "stopped",
        "message": "Processing stopped.",
    }


async def _process_video_task(video_id: str, video_path: str, frame_skip: int, send_alerts: bool):
    """Background task for video processing using MegaDetector + YOLOv8x."""
    start_time = time.time()
    total_detections = 0
    species_found = set()
    alerted_species = set()  # Track species already alerted — ONE alert per species per video
    max_threat = "none"
    threat_order = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}

    # Clear any stale cooldowns from previous runs so this video gets fresh alerts
    alert_system.clear_cooldowns()

    # Run audio analysis in parallel (analyzes full audio track at once)
    audio_detections = []
    try:
        audio_detections = await audio_detector.analyze_video_audio(video_path)
        if audio_detections:
            print(f"[AUDIO] {len(audio_detections)} audio threat(s) found — will merge with visual timeline")
            # Log audio detections to database and send alerts
            for ad in audio_detections:
                # Save to DB as incident
                await db.log_incident(
                    video_id=video_id,
                    species=ad.species,
                    confidence=ad.confidence,
                    threat_level=ad.threat_level,
                    frame_number=0,
                    timestamp_in_video=ad.timestamp,
                    bbox=(0, 0, 0, 0),
                    image_path="",
                    alert_sent=ad.threat_level in ("critical", "high"),
                )
                total_detections += 1
                species_found.add(ad.species)

                # Send email alerts for critical/high audio threats
                if ad.threat_level in ("critical", "high") and ad.species not in alerted_species:
                    print(f"[ALERT] Dispatching email for audio: {ad.species} ({ad.threat_level}, {ad.confidence:.0%})")
                    alert_record = await alert_system.dispatch_alert(
                        species=ad.species,
                        threat_level=ad.threat_level,
                        confidence=ad.confidence,
                        timestamp=ad.timestamp,
                    )
                    if alert_record:
                        alerted_species.add(ad.species)
    except Exception as e:
        print(f"[AUDIO] Audio analysis skipped: {e}")

    await db.update_video_session(video_id, status="processing")

    # Thread-safe queue for passing frame results from detection thread to async WebSocket sender
    frame_queue = queue.Queue(maxsize=50)
    processing_done = threading.Event()

    def _detection_thread():
        """Run MegaDetector + YOLOv8x detection in a separate thread."""
        detector.load_model()

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            frame_queue.put(None)
            processing_done.set()
            return

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frame_number = 0

        # Get stop event for this video
        stop_event = processing_stop_events.get(video_id)

        try:
            while True:
                # Check if stop was requested
                if stop_event and stop_event.is_set():
                    print(f"[DETECTOR] Stop requested for {video_id}")
                    break

                ret, frame = cap.read()
                if not ret:
                    break

                frame_number += 1

                if frame_number % frame_skip != 0:
                    continue

                timestamp = frame_number / fps

                # Run detection using MegaDetector + YOLOv8x (new engine)
                # process_single_frame handles everything internally
                import asyncio as _asyncio
                loop = _asyncio.new_event_loop()
                frame_result = loop.run_until_complete(detector.process_single_frame(frame))
                loop.close()

                # Set frame info on detections
                for det in frame_result.detections:
                    det.frame_number = frame_number
                    det.timestamp = timestamp
                    if not det.image_path:
                        det.image_path = detector._save_detection_frame(frame, det, video_id)

                # Encode annotated frame
                annotated = frame_result.annotated_frame if frame_result.annotated_frame is not None else frame
                _, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 65])
                frame_b64 = base64.b64encode(buf).decode("utf-8")

                frame_queue.put({
                    "frame_number": frame_number,
                    "timestamp": round(timestamp, 2),
                    "detections": frame_result.detections,
                    "frame_image": frame_b64,
                    "has_threat": frame_result.has_threat,
                })

        except Exception as e:
            print(f"[ERROR] Detection thread error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            cap.release()
            processing_done.set()

    # Start detection in background thread
    det_thread = threading.Thread(target=_detection_thread, daemon=True)
    det_thread.start()

    # Async loop: pull frames from queue and send via WebSocket
    try:
        while True:
            # Poll the queue without blocking the event loop
            try:
                result = frame_queue.get_nowait()
            except queue.Empty:
                if processing_done.is_set() and frame_queue.empty():
                    break
                await asyncio.sleep(0.05)
                continue

            if result is None:
                # Error signal from thread
                break

            # Process detections for DB and alerts
            for det in result["detections"]:
                total_detections += 1
                species_found.add(det.species)
                if threat_order.get(det.threat_level, 0) > threat_order.get(max_threat, 0):
                    max_threat = det.threat_level

                await db.log_incident(
                    video_id=video_id,
                    species=det.species,
                    confidence=det.confidence,
                    threat_level=det.threat_level,
                    frame_number=det.frame_number,
                    timestamp_in_video=det.timestamp,
                    bbox=det.bbox,
                    image_path=det.image_path,
                    alert_sent=send_alerts,
                )

                if send_alerts and det.threat_level in ("medium", "high", "critical"):
                    # Only send ONE alert per species per video (prevents 500 alerts for same elephant)
                    if det.species in alerted_species:
                        continue
                    print(f"[ALERT] Dispatching email for {det.species} ({det.threat_level}, {det.confidence:.0%})")
                    alert_record = await alert_system.dispatch_alert(
                        species=det.species,
                        threat_level=det.threat_level,
                        confidence=det.confidence,
                        timestamp=det.timestamp,
                        image_path=det.image_path,
                    )
                    if alert_record:
                        alerted_species.add(det.species)
                        await db.log_alert(
                            video_id=video_id,
                            species=det.species,
                            threat_level=det.threat_level,
                            channel=alert_record.channel,
                            recipients=",".join(alert_record.recipients),
                            message=alert_record.message[:500],
                            status=alert_record.status,
                        )

            # Send frame to frontend via WebSocket
            await ws_manager.send_update(video_id, {
                "type": "frame_update",
                "video_id": video_id,
                "frame_number": result["frame_number"],
                "timestamp": result["timestamp"],
                "has_threat": result["has_threat"],
                "detections": [
                    {
                        "species": d.species,
                        "confidence": round(float(d.confidence), 3),
                        "threat_level": d.threat_level,
                        "bbox": [int(x) for x in d.bbox],
                    }
                    for d in result["detections"]
                ],
                "frame_image": result["frame_image"],
                "total_detections_so_far": total_detections,
                "species_found": list(species_found),
            })

            # Give the event loop time to actually flush the WebSocket message
            await asyncio.sleep(0.08)

        # Wait for thread cleanup
        det_thread.join(timeout=5)

        # Processing complete
        processing_time = time.time() - start_time
        await db.update_video_session(
            video_id,
            status="completed",
            total_detections=total_detections,
            unique_species=",".join(species_found),
            max_threat_level=max_threat,
            completed_at=datetime.now(),
            processing_time_seconds=round(processing_time, 2),
        )

        processing_tasks[video_id] = "completed"

        # Send completion message
        await ws_manager.send_update(video_id, {
            "type": "processing_complete",
            "video_id": video_id,
            "total_detections": total_detections,
            "unique_species": list(species_found),
            "max_threat_level": max_threat,
            "processing_time_seconds": round(processing_time, 2),
            "audio_detections": [
                {
                    "species": ad.species,
                    "confidence": round(ad.confidence, 3),
                    "timestamp": round(ad.timestamp, 2),
                    "threat_level": ad.threat_level,
                    "category": ad.category,
                    "audio_label": ad.audio_label,
                }
                for ad in audio_detections
            ],
        })

    except Exception as e:
        processing_tasks[video_id] = "failed"
        await db.update_video_session(video_id, status="failed")
        await ws_manager.send_update(video_id, {
            "type": "error",
            "video_id": video_id,
            "message": str(e),
        })
        print(f"[ERROR] Video processing failed for {video_id}: {e}")


@app.get("/api/process/{video_id}/status")
async def get_processing_status(video_id: str):
    """Get processing status for a video."""
    session = await db.get_video_session(video_id)
    if not session:
        raise HTTPException(status_code=404, detail="Video not found")

    return {
        "video_id": video_id,
        "status": session.status,
        "total_detections": session.total_detections,
        "unique_species": session.unique_species.split(",") if session.unique_species else [],
        "max_threat_level": session.max_threat_level,
        "processing_time_seconds": session.processing_time_seconds,
    }


# ---------- Incidents & History ----------

@app.get("/api/incidents")
async def get_incidents(
    video_id: Optional[str] = None,
    species: Optional[str] = None,
    threat_level: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
):
    """Get detection incidents with optional filters."""
    incidents = await db.get_incidents(
        video_id=video_id,
        species=species,
        threat_level=threat_level,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )

    return {
        "incidents": [
            {
                "id": inc.id,
                "video_id": inc.video_id,
                "species": inc.species,
                "confidence": round(inc.confidence, 3),
                "threat_level": inc.threat_level,
                "frame_number": inc.frame_number,
                "timestamp_in_video": round(inc.timestamp_in_video, 2),
                "image_path": f"/uploads/detections/{os.path.basename(inc.image_path)}" if inc.image_path else None,
                "detected_at": inc.detected_at.isoformat() if inc.detected_at else None,
                "alert_sent": inc.alert_sent,
                "gps_latitude": settings.GPS_LATITUDE,
                "gps_longitude": settings.GPS_LONGITUDE,
            }
            for inc in incidents
        ],
        "total": await db.get_incident_count(video_id),
    }


@app.get("/api/videos")
async def get_video_sessions():
    """Get all processed video sessions."""
    sessions = await db.get_video_sessions()
    return {
        "sessions": [
            {
                "video_id": s.video_id,
                "filename": s.filename,
                "duration_seconds": round(s.duration_seconds, 1) if s.duration_seconds else 0,
                "total_frames": s.total_frames,
                "fps": round(s.fps, 1) if s.fps else 0,
                "resolution": f"{s.width}x{s.height}" if s.width else "unknown",
                "total_detections": s.total_detections,
                "unique_species": s.unique_species.split(",") if s.unique_species else [],
                "max_threat_level": s.max_threat_level,
                "status": s.status,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                "processing_time_seconds": s.processing_time_seconds,
            }
            for s in sessions
        ],
    }


# ---------- Analytics ----------

@app.get("/api/analytics")
async def get_analytics():
    """Get comprehensive analytics dashboard data."""
    analytics = await db.get_analytics()
    return analytics


@app.get("/api/analytics/heatmap")
async def get_heatmap():
    """Get detection heatmap data."""
    data = await db.get_heatmap_data()
    return {"heatmap": data}


# ---------- Alerts ----------

@app.get("/api/alerts/history")
async def get_alert_history():
    """Get alert dispatch history."""
    logs = await db.get_alert_logs()
    return {
        "alerts": [
            {
                "id": log.id,
                "video_id": log.video_id,
                "species": log.species,
                "threat_level": log.threat_level,
                "channel": log.channel,
                "recipients": log.recipients,
                "status": log.status,
                "sent_at": log.sent_at.isoformat() if log.sent_at else None,
            }
            for log in logs
        ],
        "alerts_enabled": alert_system.is_enabled,
        "email_sender": settings.EMAIL_SENDER if settings.EMAIL_ENABLED else "",
        "email_recipients": settings.EMAIL_RECIPIENTS if settings.EMAIL_ENABLED else "",
    }

@app.post("/api/alerts/test")
async def test_alert():
    """Send a test alert."""
    record = await alert_system.dispatch_alert(
        species="test_animal",
        threat_level="medium",
        confidence=0.95,
        timestamp=0.0,
    )
    alert_system.clear_cooldowns()  # Clear so tests can be repeated

    return {
        "status": "sent" if record else "no_recipients",
        "message": "Test alert dispatched" if record else "No recipients configured or alert system disabled",
        "simulated": not alert_system.is_enabled,
    }


# ---------- Custom Species (CLIP Zero-Shot) ----------

@app.get("/api/species/custom")
async def get_custom_species():
    """Get the current list of custom species being detected."""
    return {
        "species": clip_classifier.custom_species,
        "clip_loaded": clip_classifier.is_loaded,
        "description": "Open-vocabulary detection — add ANY animal/object name",
    }


@app.post("/api/species/custom")
async def set_custom_species(data: dict):
    """
    Set custom species to detect using CLIP zero-shot classification.
    Body: {"species": ["snow leopard", "red panda", "wild boar"]}
    """
    species_list = data.get("species", [])
    if not isinstance(species_list, list):
        raise HTTPException(status_code=400, detail="species must be a list of strings")

    # Load CLIP if not already loaded
    if not clip_classifier.is_loaded:
        await asyncio.to_thread(clip_classifier.load_model)

    if not clip_classifier.is_loaded:
        raise HTTPException(status_code=500, detail="CLIP model failed to load")

    # Update species list
    await asyncio.to_thread(clip_classifier.set_custom_species, species_list)

    return {
        "species": clip_classifier.custom_species,
        "count": len(species_list),
        "message": f"Now detecting: {', '.join(species_list)}" if species_list else "Custom detection cleared",
    }


@app.post("/api/species/custom/add")
async def add_custom_species(data: dict):
    """Add a single species to the detection list. Body: {"species": "snow leopard"}"""
    new_species = data.get("species", "").strip().lower()
    if not new_species:
        raise HTTPException(status_code=400, detail="species name required")

    current = clip_classifier.custom_species
    if new_species in current:
        return {"message": f"'{new_species}' already in list", "species": current}

    current.append(new_species)

    if not clip_classifier.is_loaded:
        await asyncio.to_thread(clip_classifier.load_model)

    await asyncio.to_thread(clip_classifier.set_custom_species, current)

    return {
        "added": new_species,
        "species": clip_classifier.custom_species,
        "message": f"Now also detecting: {new_species}",
    }


@app.post("/api/species/custom/remove")
async def remove_custom_species(data: dict):
    """Remove a species from the detection list. Body: {"species": "snow leopard"}"""
    target = data.get("species", "").strip().lower()
    current = clip_classifier.custom_species
    if target in current:
        current.remove(target)
        await asyncio.to_thread(clip_classifier.set_custom_species, current)

    return {
        "removed": target,
        "species": clip_classifier.custom_species,
    }


# ---------- Chatbot ----------

@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Get chatbot response for wildlife safety questions."""
    response = await chatbot.get_response(
        user_message=request.message,
        session_id=request.session_id,
        species_context=request.species_context,
    )

    return ChatResponse(
        response=response,
        ai_powered=chatbot.is_ai_enabled,
        session_id=request.session_id,
    )


@app.get("/api/chat/history/{session_id}")
async def get_chat_history(session_id: str):
    """Get chat history for a session."""
    history = chatbot.get_chat_history(session_id)
    return {
        "messages": [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp,
                "species_context": msg.species_context,
            }
            for msg in history
        ],
    }


@app.delete("/api/chat/history/{session_id}")
async def clear_chat_history(session_id: str):
    """Clear chat history for a session."""
    chatbot.clear_history(session_id)
    return {"message": "Chat history cleared"}


# ---------- Detection Frame Access ----------

@app.get("/api/frames/{video_id}")
async def get_video_frames(video_id: str):
    """Get saved frames for a video."""
    frames_dir = os.path.join(settings.UPLOAD_DIR, "frames")
    frames = []
    if os.path.exists(frames_dir):
        for f in sorted(os.listdir(frames_dir)):
            if f.startswith(video_id):
                frames.append(f"/uploads/frames/{f}")
    return {"frames": frames, "count": len(frames)}


@app.get("/api/detections/{video_id}")
async def get_detection_images(video_id: str):
    """Get cropped detection images for a video."""
    det_dir = os.path.join(settings.UPLOAD_DIR, "detections")
    images = []
    if os.path.exists(det_dir):
        for f in sorted(os.listdir(det_dir)):
            if f.startswith(video_id):
                images.append({
                    "url": f"/uploads/detections/{f}",
                    "filename": f,
                })
    return {"detections": images, "count": len(images)}


# ==================== WebSocket Endpoints ====================

@app.websocket("/ws/detection/{video_id}")
async def websocket_detection(websocket: WebSocket, video_id: str):
    """WebSocket endpoint for real-time detection updates."""
    await ws_manager.connect(websocket, video_id)
    try:
        while True:
            # Keep connection alive and listen for client messages
            data = await websocket.receive_text()
            # Client can send control messages like "pause", "resume"
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, video_id)


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    """WebSocket for live global updates (all detections)."""
    await ws_manager.connect(websocket, "global")
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, "global")


# ==================== Live Camera Feed ====================

# Active camera streams
active_camera_tasks: dict = {}


@app.websocket("/ws/camera/{camera_id}")
async def websocket_camera(websocket: WebSocket, camera_id: int):
    """
    WebSocket endpoint for live camera feed with real-time detection.
    Client sends: {"action": "start", "url": "rtsp://..."} to begin streaming.
    Server sends: {"type": "frame", "image": base64, "fps": N} and {"type": "detection", "detections": [...]}
    """
    await websocket.accept()
    camera_task = None
    stop_event = asyncio.Event()

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)

            if msg.get("action") == "start":
                stream_url = msg.get("url", "")
                if not stream_url:
                    await websocket.send_json({"type": "error", "message": "No stream URL provided"})
                    continue

                # Stop existing stream if any
                if camera_task and not camera_task.done():
                    stop_event.set()
                    await asyncio.sleep(0.5)
                    stop_event.clear()

                # Start new stream processing
                camera_task = asyncio.create_task(
                    _process_camera_stream(websocket, camera_id, stream_url, stop_event)
                )

            elif msg.get("action") == "stop":
                stop_event.set()
                await websocket.send_json({"type": "stopped"})

            elif data == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        stop_event.set()
        if camera_task and not camera_task.done():
            camera_task.cancel()


async def _process_camera_stream(
    websocket: WebSocket,
    camera_id: int,
    stream_url: str,
    stop_event: asyncio.Event,
):
    """
    Process a live camera stream with real-time detection.
    Maintains persistent tracker across frames for consistent animal IDs.
    Saves detection clips and triggers alerts for dangerous wildlife.
    """
    from collections import deque

    detector.load_model()

    # Handle webcam (numeric) vs URL
    try:
        source = int(stream_url) if stream_url.isdigit() else stream_url
    except ValueError:
        source = stream_url

    cap = await asyncio.to_thread(cv2.VideoCapture, source)

    if not cap.isOpened():
        await websocket.send_json({"type": "error", "message": f"Cannot open stream: {stream_url}"})
        return

    # Initialize detection (no tracker needed - MegaDetector handles it)

    frame_count = 0
    start_time = time.time()
    process_every_n = 3  # Process every 3rd frame for performance
    last_alert_time = 0  # Alert cooldown tracking
    alerted_species_camera = set()  # One alert per species per camera session
    total_detections = 0
    species_seen = set()

    # Frame buffer for clip saving (5 seconds at ~30fps)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    buffer_size = int(fps * settings.CLIP_BUFFER_SECONDS)
    frame_buffer = deque(maxlen=buffer_size)

    try:
        while not stop_event.is_set():
            ret, frame = await asyncio.to_thread(cap.read)
            if not ret:
                await websocket.send_json({"type": "error", "message": "Stream ended or connection lost"})
                break

            frame_count += 1
            frame_buffer.append(frame.copy())
            elapsed = time.time() - start_time
            current_fps = int(frame_count / elapsed) if elapsed > 0 else 0

            # Run detection with tracking on every Nth frame
            detections = []
            if frame_count % process_every_n == 0:
                # Use process_single_frame with our persistent camera tracker
                frame_result = await detector.process_single_frame(frame)

                detections = [
                    {
                        "species": d.species,
                        "confidence": round(d.confidence, 3),
                        "threat_level": d.threat_level,
                        "bbox": d.bbox,
                    }
                    for d in frame_result.detections
                ]

                # Use annotated frame (has bounding boxes + tracker IDs)
                if frame_result.annotated_frame is not None:
                    frame = frame_result.annotated_frame

                # Send detections with tracker IDs
                if detections:
                    total_detections += len(detections)
                    for d in detections:
                        species_seen.add(d["species"])

                    await websocket.send_json({
                        "type": "detection",
                        "camera_id": camera_id,
                        "detections": detections,
                        "total_detections": total_detections,
                        "species_seen": list(species_seen),
                    })

                    # Trigger alerts for dangerous detections (with cooldown)
                    current_time = time.time()
                    for det in detections:
                        if det["threat_level"] in ("high", "critical"):
                            if det["species"] in alerted_species_camera:
                                continue  # Already alerted for this species
                            if current_time - last_alert_time >= settings.ALERT_COOLDOWN_SECONDS:
                                await alert_system.dispatch_alert(
                                    species=det["species"],
                                    threat_level=det["threat_level"],
                                    confidence=det["confidence"],
                                )
                                alerted_species_camera.add(det["species"])
                                last_alert_time = current_time
                                break  # One alert per cooldown period

            # Encode and send frame (every 2nd frame to reduce bandwidth)
            if frame_count % 2 == 0:
                display_frame_out = frame

                # Resize for streaming efficiency
                h, w = display_frame_out.shape[:2]
                if w > 640:
                    scale = 640 / w
                    display_frame_out = cv2.resize(display_frame_out, (640, int(h * scale)))

                _, buffer = cv2.imencode(".jpg", display_frame_out, [cv2.IMWRITE_JPEG_QUALITY, 50])
                frame_b64 = base64.b64encode(buffer).decode("utf-8")

                await websocket.send_json({
                    "type": "frame",
                    "camera_id": camera_id,
                    "image": frame_b64,
                    "fps": current_fps,
                    "frame_number": frame_count,
                })

            # Small delay to prevent overwhelming
            await asyncio.sleep(0.03)

    except Exception as e:
        await websocket.send_json({"type": "error", "message": str(e)})
    finally:
        cap.release()
