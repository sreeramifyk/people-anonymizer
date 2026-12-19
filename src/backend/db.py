"""
Database Module for People Anonymizer

Manages SQLite database for:
- Detection event logging
- Zone intrusion events
- Alert history
- System metrics

Usage:
    from db import get_db, Event
    async with get_db() as db:
        event = Event(...)
        db.add(event)
        await db.commit()
"""


from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, JSON,
    select, delete,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from config import settings

Base = declarative_base()


# ==================== Models ====================


class DetectionEvent(Base):
    __tablename__ = "detection_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    num_persons = Column(Integer, default=0)
    num_faces = Column(Integer, default=0)
    detection_time_ms = Column(Float)
    fps = Column(Float)
    frame_snapshot_path = Column(String, nullable=True)
    extra_data = Column(JSON, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "num_persons": self.num_persons,
            "num_faces": self.num_faces,
            "detection_time_ms": self.detection_time_ms,
            "fps": self.fps,
            "frame_snapshot_path": self.frame_snapshot_path,
            "extra_data": self.extra_data,
        }


class ZoneIntrusionEvent(Base):
    __tablename__ = "zone_intrusion_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    zone_id = Column(String, index=True)
    zone_name = Column(String)
    num_persons_in_zone = Column(Integer, default=0)
    duration_seconds = Column(Float)
    alert_sent = Column(Boolean, default=False)
    frame_snapshot_path = Column(String, nullable=True)
    extra_data = Column(JSON, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "zone_id": self.zone_id,
            "zone_name": self.zone_name,
            "num_persons_in_zone": self.num_persons_in_zone,
            "duration_seconds": self.duration_seconds,
            "alert_sent": self.alert_sent,
            "frame_snapshot_path": self.frame_snapshot_path,
            "extra_data": self.extra_data,
        }


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    alert_type = Column(String)
    message = Column(Text)
    recipient = Column(String)
    success = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)
    extra_data = Column(JSON, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "alert_type": self.alert_type,
            "message": self.message,
            "recipient": self.recipient,
            "success": self.success,
            "error_message": self.error_message,
            "extra_data": self.extra_data,
        }


class SystemMetric(Base):
    __tablename__ = "system_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    metric_name = Column(String, index=True)
    metric_value = Column(Float)
    unit = Column(String)
    extra_data = Column(JSON, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "metric_name": self.metric_name,
            "metric_value": self.metric_value,
            "unit": self.unit,
            "extra_data": self.extra_data,
        }


# ==================== Database Setup ====================
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Database initialized")


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# ==================== CRUD Operations ====================


async def create_detection_event(
    db: AsyncSession,
    num_persons: int,
    num_faces: int,
    detection_time_ms: float,
    fps: float,
    frame_snapshot_path: Optional[str] = None,
    extra_data: Optional[dict] = None,
) -> DetectionEvent:
    event = DetectionEvent(
        num_persons=num_persons,
        num_faces=num_faces,
        detection_time_ms=detection_time_ms,
        fps=fps,
        frame_snapshot_path=frame_snapshot_path,
        extra_data=extra_data,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def create_zone_intrusion_event(
    db: AsyncSession,
    zone_id: str,
    zone_name: str,
    num_persons_in_zone: int,
    duration_seconds: float,
    alert_sent: bool = False,
    frame_snapshot_path: Optional[str] = None,
    extra_data: Optional[dict] = None,
) -> ZoneIntrusionEvent:
    event = ZoneIntrusionEvent(
        zone_id=zone_id,
        zone_name=zone_name,
        num_persons_in_zone=num_persons_in_zone,
        duration_seconds=duration_seconds,
        alert_sent=alert_sent,
        frame_snapshot_path=frame_snapshot_path,
        extra_data=extra_data,
    )
    print("create_zone_intrusion_event CALLED")
    print(zone_id, zone_name, num_persons_in_zone)
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def create_alert_event(
    db: AsyncSession,
    alert_type: str,
    message: str,
    recipient: str,
    success: bool,
    error_message: Optional[str] = None,
    extra_data: Optional[dict] = None,
) -> AlertEvent:
    event = AlertEvent(
        alert_type=alert_type,
        message=message,
        recipient=recipient,
        success=success,
        error_message=error_message,
        extra_data=extra_data,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def get_recent_detection_events(
    db: AsyncSession,
    limit: int = 100,
    since: Optional[datetime] = None,
) -> List[DetectionEvent]:
    query = select(DetectionEvent).order_by(DetectionEvent.timestamp.desc()).limit(limit)
    if since:
        query = query.where(DetectionEvent.timestamp >= since)
    result = await db.execute(query)
    return result.scalars().all()


async def get_recent_zone_intrusions(
    db: AsyncSession,
    zone_id: Optional[str] = None,
    limit: int = 100,
    since: Optional[datetime] = None,
) -> List[ZoneIntrusionEvent]:
    query = (
        select(ZoneIntrusionEvent)
        .order_by(ZoneIntrusionEvent.timestamp.desc())
        .limit(limit)
    )
    if zone_id:
        query = query.where(ZoneIntrusionEvent.zone_id == zone_id)
    if since:
        query = query.where(ZoneIntrusionEvent.timestamp >= since)
    result = await db.execute(query)
    return result.scalars().all()


async def cleanup_old_events(db: AsyncSession, retention_days: int = None):
    if retention_days is None:
        retention_days = settings.EVENT_RETENTION_DAYS

    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

    await db.execute(delete(DetectionEvent).where(DetectionEvent.timestamp < cutoff_date))
    await db.execute(delete(ZoneIntrusionEvent).where(ZoneIntrusionEvent.timestamp < cutoff_date))
    await db.execute(delete(AlertEvent).where(AlertEvent.timestamp < cutoff_date))
    await db.execute(delete(SystemMetric).where(SystemMetric.timestamp < cutoff_date))
    await db.commit()

    print(f"✓ Cleaned up events older than {retention_days} days")


async def get_statistics(db: AsyncSession, since: Optional[datetime] = None) -> dict:
    if since is None:
        since = datetime.utcnow() - timedelta(days=1)

    detection_result = await db.execute(
        select(DetectionEvent).where(DetectionEvent.timestamp >= since)
    )
    detections = detection_result.scalars().all()

    intrusion_result = await db.execute(
        select(ZoneIntrusionEvent).where(ZoneIntrusionEvent.timestamp >= since)
    )
    intrusions = intrusion_result.scalars().all()

    alert_result = await db.execute(
        select(AlertEvent).where(AlertEvent.timestamp >= since)
    )
    alerts = alert_result.scalars().all()

    n_det = len(detections)

    # FIX: avg_fps was missing the zero-guard — would ZeroDivisionError on empty DB
    return {
        "period_start": since.isoformat(),
        "period_end": datetime.utcnow().isoformat(),
        "total_detection_events": n_det,
        "total_persons_detected": sum(d.num_persons for d in detections),
        "total_faces_detected": sum(d.num_faces for d in detections),
        "avg_detection_time_ms": (
            sum(d.detection_time_ms for d in detections) / n_det if n_det else 0
        ),
        "avg_fps": (
            sum(d.fps for d in detections) / n_det if n_det else 0
        ),
        "total_zone_intrusions": len(intrusions),
        "total_alerts_sent": sum(1 for a in alerts if a.success),
        "total_alerts_failed": sum(1 for a in alerts if not a.success),
    }
