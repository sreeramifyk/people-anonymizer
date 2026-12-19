"""
FastAPI Backend for People Anonymizer + Zone Intrusion Alert System
 
Provides REST API and WebSocket endpoints for:
- Health checks
- Image inference
- Real-time video streaming
- Zone management
- Event querying
- System statistics
 
Usage:
    uvicorn app:app --host 0.0.0.0 --port 8000 --reload
"""
 
import asyncio
import base64
import cv2
import numpy as np
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import (
    FastAPI,
    WebSocket,
    WebSocketDisconnect,
    HTTPException,
    Depends,
    File,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
import io
import os
import logging
from starlette.websockets import WebSocketState
from config import settings
from inference import get_inference_engine, InferenceEngine
from alerts import get_alert_manager, AlertManager, Zone
import sqlite3
from db import (
    init_db,
    get_db,
    AsyncSession,
    create_detection_event,
    create_zone_intrusion_event,
    create_alert_event,
    get_recent_detection_events,
    get_recent_zone_intrusions,
    get_statistics,
    cleanup_old_events,
)

print("DATABASE URL:", settings.DATABASE_URL)
print("SMTP_HOST:", settings.SMTP_HOST)
print("SMTP_USER:", settings.SMTP_USER)
print("EMAIL_FROM:", settings.EMAIL_FROM)
print("ALERT_EMAIL:", settings.ALERT_EMAIL)


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="CPU-optimized people detection, anonymization, and zone intrusion alert system",
)
 
# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)
 
log_dir = os.path.dirname(settings.LOG_FILE)
os.makedirs(log_dir, exist_ok=True)
 
# Configure logging
logging.basicConfig(
    filename=settings.LOG_FILE,
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s | %(levelname)s | %(message)s"
)
 
logging.info("Application started")
 
# ==================== Pydantic Models ====================
 
 
class ZoneCreate(BaseModel):
    """Zone creation request."""
 
    id: str
    name: str
    polygon: List[List[int]]  # [[x1,y1], [x2,y2], ...]
    enabled: bool = True
    alert_cooldown: int = 300
 
 
class ZoneUpdate(BaseModel):
    """Zone update request."""
 
    name: Optional[str] = None
    polygon: Optional[List[List[int]]] = None
    enabled: Optional[bool] = None
    alert_cooldown: Optional[int] = None
 
 
class DetectionRequest(BaseModel):
    """Detection request with base64 image."""
 
    image: str  # base64 encoded
    anonymize: bool = True
    draw_detections: bool = False
 
 
class SettingsUpdate(BaseModel):
    """Runtime settings update."""
 
    detection_confidence: Optional[float] = None
    face_confidence: Optional[float] = None
    anonymization_mode: Optional[str] = None
    enable_alerts: Optional[bool] = None
 
 
# ==================== Startup/Shutdown ====================
 
 
@app.on_event("startup")
async def startup_event():
    """Initialize system on startup."""
    print(f"\n{'='*60}")
    print(f"{settings.APP_NAME} v{settings.APP_VERSION}")
    print(f"{'='*60}\n")
 
    # Initialize database
    await init_db()
 
    # Initialize inference engine
    _ = get_inference_engine()
 
    # Initialize alert manager
    _ = get_alert_manager()
 
    print(f"\n✓ Server ready at http://{settings.HOST}:{settings.PORT}")
    print(f"✓ API docs at http://{settings.HOST}:{settings.PORT}/docs\n")
    print("Open browser: http://localhost:8080/templates/index.html")
    print(" **API Docs**: http://localhost:8000/docs")
    print("for database info: dir -recurse events.db ")
 
@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    print("\nShutting down...")
 
 
# ==================== Health Check ====================
 
 
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": settings.APP_VERSION,
    }
 
 
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }
 
 
# ==================== Detection Endpoints ====================
 
 
@app.post("/predict")
async def predict(
    file: UploadFile = File(...),
    anonymize: bool = True,
    draw_detections: bool = False,
):
    """
    Process uploaded image and return detections.
 
    Args:
        file: Image file
        anonymize: Whether to anonymize faces
        draw_detections: Whether to draw detection boxes
 
    Returns:
        JSON with detections and anonymized image (base64)
    """
    try:
        # Read image
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        h, w = frame.shape[:2]
 
        if frame is None:
            raise HTTPException(status_code=400, detail="Invalid image")
 
        # Get inference engine
        engine = get_inference_engine()
        engine.reset_tracking()
 
        # Process frame
        detections, anonymized_frame = engine.process_frame(frame, anonymize=anonymize)
 
        # Draw detections if requested
        if draw_detections:
            anonymized_frame = engine.draw_detections(anonymized_frame, detections, draw_boxes=True, draw_labels= False)
 
        # Encode result
        _, buffer = cv2.imencode(
            ".jpg", anonymized_frame, [cv2.IMWRITE_JPEG_QUALITY, settings.JPEG_QUALITY]
        )
        image_base64 = base64.b64encode(buffer).decode("utf-8")
 
        return {
            "detections": detections,
            "image": image_base64,
            "timestamp": datetime.now().isoformat(),
        }
 
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
 
 
# ==================== WebSocket Streaming ====================
 
 
class ConnectionManager:
    """Manages WebSocket connections."""
 
    def __init__(self):
        self.active_connections: List[WebSocket] = []
 
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        
        for conn in self.active_connections:
            try:
                await conn.close()
            except:
                pass
 
        self.active_connections.append(websocket)
 
        print("Client connected")
 
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            print("Client connected")
 
    async def send_json(self, websocket: WebSocket, data: dict):
        try:
            await websocket.send_json(data)
        except Exception:
            self.disconnect(websocket)
 
manager = ConnectionManager()
 
 
 
@app.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time video streaming.
 
    Client sends frames as base64, server returns anonymized frames with detections.
    """
    await manager.connect(websocket)
    engine = get_inference_engine()
    alert_mgr = get_alert_manager()
    processing = False  # backpressure flag
    frame_count = 0

    try:
        while True:
            # Receive frame from client
            data = await websocket.receive_json()
            
            # Skip if still processing previous frame — prevents queue buildup
            if processing:
                continue
 
            # Decode frame
            image_base64 = data.get("frame")
            if not image_base64:
                continue
 
            processing = True
            try:
                image_bytes = base64.b64decode(image_base64)
                nparr = np.frombuffer(image_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
 
                if frame is None:
                    continue

                frame_count += 1
 
                # Process frame
                detections, anonymized_frame = engine.process_frame(frame, anonymize=True)

                # Check zones
                zone_events = await alert_mgr.check_zones(
                    detections.get("persons", []), frame
                )

                # Log detection stats
                if frame_count % 10 == 0:
                    async for session in get_db():
                        await create_detection_event(
                            session,
                            num_persons=len(detections.get("persons", [])),
                            num_faces=len(detections.get("faces", [])),
                            detection_time_ms=detections.get("inference_time_ms", 0),
                            fps=detections.get("fps", 0)
                        )

                

                # Log zone events
                if frame_count % 30 == 0:
                    for event in zone_events:
                        async for session in get_db():
                            await create_zone_intrusion_event(
                                session,
                                zone_id=event["zone_id"],
                                zone_name=event["zone_name"],
                                num_persons_in_zone=event["num_persons"],
                                duration_seconds=event.get("time_in_zone", 0),
                                alert_sent=event.get("alert_sent", False)
                            )

                        if event.get("alert_sent"):
                            async for session in get_db():
                                await create_alert_event(
                                    session,
                                    alert_type="zone_intrusion",
                                    message=f"{event['num_persons']} person(s) in {event['zone_name']}",
                                    recipient=settings.ALERT_EMAIL,
                                    success=True
                                )

                # Draw zones
                anonymized_frame = alert_mgr.draw_zones(anonymized_frame)
 
                # Encode result
                _, buffer = cv2.imencode(
                    ".jpg",
                    anonymized_frame,
                    [cv2.IMWRITE_JPEG_QUALITY, settings.JPEG_QUALITY],
                )
                result_base64 = base64.b64encode(buffer).decode("utf-8")
 
                response = {
                    "frame": result_base64,
                    "detections": detections,
                    "zone_events": zone_events,
                    "timestamp": datetime.now().isoformat(),
                }
 
                await manager.send_json(websocket, response)
 
            finally:
                processing = False
 
    except WebSocketDisconnect:
        print("Client disconnected")
        manager.disconnect(websocket)
 
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)
 
    finally:
        print("Stream closed")
 
 
# ==================== Zone Management ====================
 
 
@app.post("/zones")
async def create_zone(zone_data: ZoneCreate):
    """Create a new zone."""
    alert_mgr = get_alert_manager()
 
    # Convert polygon format
    polygon = [(p[0], p[1]) for p in zone_data.polygon]
 
    zone = Zone(
        id=zone_data.id,
        name=zone_data.name,
        polygon=polygon,
        enabled=zone_data.enabled,
        alert_cooldown=zone_data.alert_cooldown,
    )
 
    alert_mgr.add_zone(zone)
 
    return {"message": "Zone created", "zone_id": zone.id}
 
 
@app.get("/zones")
async def get_zones():
    """Get all zones."""
    alert_mgr = get_alert_manager()
    zones = alert_mgr.get_zones()
 
    return {
        "zones": [
            {
                "id": z.id,
                "name": z.name,
                "polygon": z.polygon,
                "enabled": z.enabled,
                "alert_cooldown": z.alert_cooldown,
            }
            for z in zones
        ]
    }
 
 
@app.delete("/zones/{zone_id}")
async def delete_zone(zone_id: str):
    """Delete a zone."""
    alert_mgr = get_alert_manager()
    alert_mgr.remove_zone(zone_id)
    return {"message": "Zone deleted"}
 
 
# ==================== Event History ====================
 
 
@app.get("/events/detections")
async def get_detection_events(
    limit: int = 100, since_hours: int = 24, db: AsyncSession = Depends(get_db)
):
    """Get recent detection events."""
    since = datetime.now() - timedelta(hours=since_hours)
 
    async for session in get_db():
        events = await get_recent_detection_events(session, limit=limit, since=since)
        return {"events": [e.to_dict() for e in events]}
 
 
@app.get("/events/intrusions")
async def get_intrusion_events(
    zone_id: Optional[str] = None,
    limit: int = 100,
    since_hours: int = 24,
):
    """Get recent zone intrusion events."""
    since = datetime.now() - timedelta(hours=since_hours)
 
    async for session in get_db():
        events = await get_recent_zone_intrusions(
            session, zone_id=zone_id, limit=limit, since=since
        )
        return {"events": [e.to_dict() for e in events]}
 
 
@app.get("/statistics")
async def get_system_statistics(since_hours: int = 24):
    """Get system statistics."""
    since = datetime.now() - timedelta(hours=since_hours)
 
    async for session in get_db():
        stats = await get_statistics(session, since=since)
        return stats
 
 
# ==================== Settings Management ====================
 
 
@app.get("/settings")
async def get_settings():
    """Get current settings."""
    return {
        "detection_confidence": settings.DETECTION_CONFIDENCE,
        "face_confidence": settings.FACE_CONFIDENCE,
        "anonymization_mode": settings.ANONYMIZATION_MODE,
        "enable_alerts": settings.ENABLE_ALERTS,
        "enable_zone_detection": settings.ENABLE_ZONE_DETECTION,
        "input_size": settings.INPUT_SIZE,
        "skip_frames": settings.SKIP_FRAMES,
    }
 
 
@app.post("/settings")
async def update_settings(updates: SettingsUpdate):
    """Update settings at runtime."""
    from config import update_setting
 
    updated = []
 
    if updates.detection_confidence is not None:
        update_setting("DETECTION_CONFIDENCE", updates.detection_confidence)
        updated.append("detection_confidence")
 
    if updates.face_confidence is not None:
        update_setting("FACE_CONFIDENCE", updates.face_confidence)
        updated.append("face_confidence")
 
    if updates.anonymization_mode is not None:
        update_setting("ANONYMIZATION_MODE", updates.anonymization_mode)
        updated.append("anonymization_mode")
 
    if updates.enable_alerts is not None:
        update_setting("ENABLE_ALERTS", updates.enable_alerts)
        updated.append("enable_alerts")
 
    return {"message": "Settings updated", "updated_fields": updated}
 
 
# ==================== Maintenance ====================
 
 
@app.post("/maintenance/cleanup")
async def cleanup_events(retention_days: int = None):
    """Cleanup old events."""
    async for session in get_db():
        await cleanup_old_events(session, retention_days=retention_days)
        return {
            "message": f"Cleaned up events older than {retention_days or settings.EVENT_RETENTION_DAYS} days"
        }
 
# ======================test-alert======================
 
 
 
 
@app.post("/test-alert")
async def test_alert():
 
    alert_manager = get_alert_manager()
 
    # create temporary test zone
    test_zone = Zone(
        id="test",
        name="Test Zone",
        polygon=[(0,0),(100,0),(100,100),(0,100)]
    )
 
    try:
        await alert_manager.send_zone_alert(
            test_zone,
            num_persons=1
        )
 
        return {"status": "success", "message": "Test email sent"}
 
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/test-db")
async def test_db():

    async for session in get_db():

        await create_zone_intrusion_event(
            session,
            zone_id="test",
            zone_name="Test Zone",
            num_persons_in_zone=1,
            duration_seconds=0.5,
            alert_sent=False
        )

    return {"status": "written"}   
 
# ==================== Run Server ====================
 
if __name__ == "__main__":
    import uvicorn
 
    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
 