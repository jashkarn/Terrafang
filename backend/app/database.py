"""
Database layer for incident logging and analytics.
Uses SQLAlchemy with async SQLite for storing detection events.
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text,
    create_engine, func, desc
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.future import select

from .config import settings

# Database setup
Base = declarative_base()

# Async engine and session
engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


# ==================== Models ====================

class Incident(Base):
    """Stores each wildlife detection event."""
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    video_id = Column(String(64), nullable=False, index=True)
    species = Column(String(50), nullable=False, index=True)
    confidence = Column(Float, nullable=False)
    threat_level = Column(String(20), nullable=False, index=True)
    frame_number = Column(Integer, nullable=False)
    timestamp_in_video = Column(Float, nullable=False)
    bbox_x1 = Column(Integer)
    bbox_y1 = Column(Integer)
    bbox_x2 = Column(Integer)
    bbox_y2 = Column(Integer)
    image_path = Column(String(255))
    detected_at = Column(DateTime, default=lambda: datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None), index=True)
    alert_sent = Column(Boolean, default=False)
    notes = Column(Text, default="")


class VideoSession(Base):
    """Stores metadata about processed video sessions."""
    __tablename__ = "video_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    video_id = Column(String(64), unique=True, nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500))
    duration_seconds = Column(Float)
    total_frames = Column(Integer)
    fps = Column(Float)
    width = Column(Integer)
    height = Column(Integer)
    total_detections = Column(Integer, default=0)
    unique_species = Column(String(500), default="")
    max_threat_level = Column(String(20), default="none")
    status = Column(String(20), default="pending")  # pending, processing, completed, failed
    started_at = Column(DateTime, default=lambda: datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None))
    completed_at = Column(DateTime, nullable=True)
    processing_time_seconds = Column(Float, nullable=True)


class AlertLog(Base):
    """Stores alert dispatch history."""
    __tablename__ = "alert_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    video_id = Column(String(64), index=True)
    species = Column(String(50), nullable=False)
    threat_level = Column(String(20), nullable=False)
    channel = Column(String(20), nullable=False)  # sms, whatsapp
    recipients = Column(Text)
    message = Column(Text)
    status = Column(String(20), default="sent")  # sent, failed, simulated
    sent_at = Column(DateTime, default=lambda: datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None))


# ==================== Database Operations ====================

class DatabaseManager:
    """Handles all database operations for the wildlife detection system."""

    async def init_db(self):
        """Create all tables."""
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("[DATABASE] Tables created successfully")

    # ---------- Incident Operations ----------

    async def log_incident(
        self,
        video_id: str,
        species: str,
        confidence: float,
        threat_level: str,
        frame_number: int,
        timestamp_in_video: float,
        bbox: tuple = (0, 0, 0, 0),
        image_path: str = "",
        alert_sent: bool = False,
    ) -> int:
        """Log a detection incident to the database."""
        async with async_session() as session:
            incident = Incident(
                video_id=video_id,
                species=species,
                confidence=confidence,
                threat_level=threat_level,
                frame_number=frame_number,
                timestamp_in_video=timestamp_in_video,
                bbox_x1=bbox[0],
                bbox_y1=bbox[1],
                bbox_x2=bbox[2],
                bbox_y2=bbox[3],
                image_path=image_path,
                alert_sent=alert_sent,
            )
            session.add(incident)
            await session.commit()
            return incident.id

    async def get_incidents(
        self,
        video_id: Optional[str] = None,
        species: Optional[str] = None,
        threat_level: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list:
        """Query incidents with optional filters."""
        async with async_session() as session:
            query = select(Incident).order_by(desc(Incident.detected_at))

            if video_id:
                query = query.where(Incident.video_id == video_id)
            if species:
                query = query.where(Incident.species == species)
            if threat_level:
                query = query.where(Incident.threat_level == threat_level)
            if date_from:
                try:
                    from_dt = datetime.strptime(date_from, "%Y-%m-%d")
                    query = query.where(Incident.detected_at >= from_dt)
                except ValueError:
                    pass
            if date_to:
                try:
                    to_dt = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
                    query = query.where(Incident.detected_at < to_dt)
                except ValueError:
                    pass

            query = query.limit(limit).offset(offset)
            result = await session.execute(query)
            return result.scalars().all()

    async def get_incident_count(self, video_id: Optional[str] = None) -> int:
        """Get total incident count."""
        async with async_session() as session:
            query = select(func.count(Incident.id))
            if video_id:
                query = query.where(Incident.video_id == video_id)
            result = await session.execute(query)
            return result.scalar() or 0

    # ---------- Video Session Operations ----------

    async def create_video_session(
        self,
        video_id: str,
        filename: str,
        file_path: str = "",
        duration_seconds: float = 0,
        total_frames: int = 0,
        fps: float = 0,
        width: int = 0,
        height: int = 0,
    ) -> int:
        """Create a new video processing session record."""
        async with async_session() as session:
            video_session = VideoSession(
                video_id=video_id,
                filename=filename,
                file_path=file_path,
                duration_seconds=duration_seconds,
                total_frames=total_frames,
                fps=fps,
                width=width,
                height=height,
                status="pending",
            )
            session.add(video_session)
            await session.commit()
            return video_session.id

    async def update_video_session(self, video_id: str, **kwargs):
        """Update a video session record."""
        async with async_session() as session:
            query = select(VideoSession).where(VideoSession.video_id == video_id)
            result = await session.execute(query)
            video_session = result.scalar_one_or_none()

            if video_session:
                for key, value in kwargs.items():
                    if hasattr(video_session, key):
                        setattr(video_session, key, value)
                await session.commit()

    async def get_video_sessions(self, limit: int = 50) -> list:
        """Get recent video sessions."""
        async with async_session() as session:
            query = select(VideoSession).order_by(desc(VideoSession.started_at)).limit(limit)
            result = await session.execute(query)
            return result.scalars().all()

    async def get_video_session(self, video_id: str) -> Optional[VideoSession]:
        """Get a specific video session."""
        async with async_session() as session:
            query = select(VideoSession).where(VideoSession.video_id == video_id)
            result = await session.execute(query)
            return result.scalar_one_or_none()

    # ---------- Alert Log Operations ----------

    async def log_alert(
        self,
        video_id: str,
        species: str,
        threat_level: str,
        channel: str,
        recipients: str,
        message: str,
        status: str = "sent",
    ) -> int:
        """Log an alert dispatch."""
        async with async_session() as session:
            alert = AlertLog(
                video_id=video_id,
                species=species,
                threat_level=threat_level,
                channel=channel,
                recipients=recipients,
                message=message,
                status=status,
            )
            session.add(alert)
            await session.commit()
            return alert.id

    async def get_alert_logs(self, limit: int = 50) -> list:
        """Get recent alert logs."""
        async with async_session() as session:
            query = select(AlertLog).order_by(desc(AlertLog.sent_at)).limit(limit)
            result = await session.execute(query)
            return result.scalars().all()

    # ---------- Analytics Operations ----------

    async def get_analytics(self) -> dict:
        """Get comprehensive analytics data."""
        async with async_session() as session:
            # Total incidents
            total_incidents = await session.execute(select(func.count(Incident.id)))
            total_incidents = total_incidents.scalar() or 0

            # Species distribution
            species_query = select(
                Incident.species,
                func.count(Incident.id).label("count")
            ).group_by(Incident.species).order_by(desc("count"))
            species_result = await session.execute(species_query)
            species_distribution = [
                {"species": row[0], "count": row[1]}
                for row in species_result.all()
            ]

            # Threat level distribution
            threat_query = select(
                Incident.threat_level,
                func.count(Incident.id).label("count")
            ).group_by(Incident.threat_level)
            threat_result = await session.execute(threat_query)
            threat_distribution = [
                {"threat_level": row[0], "count": row[1]}
                for row in threat_result.all()
            ]

            # Recent activity (last 7 days)
            week_ago = datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None) - timedelta(days=7)
            daily_query = select(
                func.date(Incident.detected_at).label("date"),
                func.count(Incident.id).label("count")
            ).where(
                Incident.detected_at >= week_ago
            ).group_by("date").order_by("date")
            daily_result = await session.execute(daily_query)
            daily_activity = [
                {"date": str(row[0]), "count": row[1]}
                for row in daily_result.all()
            ]

            # Total videos processed
            total_videos = await session.execute(select(func.count(VideoSession.id)))
            total_videos = total_videos.scalar() or 0

            # Total alerts sent
            total_alerts = await session.execute(select(func.count(AlertLog.id)))
            total_alerts = total_alerts.scalar() or 0

            # Average confidence
            avg_confidence = await session.execute(select(func.avg(Incident.confidence)))
            avg_confidence = avg_confidence.scalar() or 0

            # Most common species
            most_common = species_distribution[0]["species"] if species_distribution else "None"

            # Highest threat detected
            threat_order = {"critical": 4, "high": 3, "medium": 2, "low": 1, "none": 0}
            highest_threat = "none"
            for td in threat_distribution:
                if threat_order.get(td["threat_level"], 0) > threat_order.get(highest_threat, 0):
                    highest_threat = td["threat_level"]

            return {
                "total_incidents": total_incidents,
                "total_videos_processed": total_videos,
                "total_alerts_sent": total_alerts,
                "average_confidence": round(float(avg_confidence), 2),
                "most_common_species": most_common,
                "highest_threat_detected": highest_threat,
                "species_distribution": species_distribution,
                "threat_distribution": threat_distribution,
                "daily_activity": daily_activity,
            }

    async def get_heatmap_data(self) -> list:
        """Get detection time heatmap data (hour of day vs day of week)."""
        async with async_session() as session:
            query = select(Incident.detected_at).order_by(desc(Incident.detected_at)).limit(1000)
            result = await session.execute(query)
            incidents = result.scalars().all()

            heatmap = {}
            for ts in incidents:
                if ts:
                    day = ts.strftime("%A")
                    hour = ts.hour
                    key = f"{day}_{hour}"
                    heatmap[key] = heatmap.get(key, 0) + 1

            return [
                {"day": k.split("_")[0], "hour": int(k.split("_")[1]), "count": v}
                for k, v in heatmap.items()
            ]


# Singleton instance
db = DatabaseManager()
