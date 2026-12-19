"""
Configuration Module for People Anonymizer Backend

Manages all configuration settings including:
- Model paths and inference settings
- Anonymization parameters
- Zone detection settings
- Alert configurations
- Database settings
- Email settings

Usage:
    from config import settings
    print(settings.DETECTION_CONFIDENCE)
"""

import os
from pathlib import Path
from typing import List, Tuple
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator

PROJECT_ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # ==================== Application ====================
    APP_NAME: str = "People Anonymizer"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ==================== Paths ====================
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    MODELS_DIR: Path = BASE_DIR / "models1"
    DATA_DIR: Path = BASE_DIR / "data"
    LOGS_DIR: Path = BASE_DIR / "logs"

    # ==================== Model Settings ====================
    # Person detection model
    PERSON_MODEL_PATH: str = "models1/person_yolov8n.onnx"
    PERSON_MODEL_FORMAT: str = "onnx"  # onnx, torchscript, pytorch
    PERSON_MODEL_QUANTIZED: bool = False  # Use INT8 quantized version

    # Face detection model
    FACE_MODEL_PATH: str = "models1/face_yolov8n.onnx"
    FACE_MODEL_FORMAT: str = "onnx"
    FACE_MODEL_QUANTIZED: bool = False
    MODEL_BACKEND: str = "onnx"
    ENABLE_INFERENCE: bool = True
    
    # Inference settings
    DETECTION_CONFIDENCE: float = 0.35  # Person detection confidence threshold
    FACE_CONFIDENCE: float = 0.40  # Face detection confidence threshold
    MAX_DETECTIONS: int = 20  # Maximum detections per frame
    INPUT_SIZE: Tuple[int, int] = (416, 416)  # (width, height)

    # CPU optimization
    USE_ONNX_RUNTIME: bool = True  # Use ONNX Runtime for faster inference
    NUM_THREADS: int = 6  # Number of threads for inference
    SKIP_FRAMES: int = 1  # Process every Nth frame (1 = no skip)

    # ==================== Tracking ====================

    ENABLE_TRACKING: bool = True
    TRACK_THRESH: float = 0.4
    TRACK_BUFFER: int = 30
    MATCH_THRESH: float = 0.8
    TRACK_FRAME_RATE: int = 30

    # ==================== Anonymization ====================
    ANONYMIZATION_MODE: str = "blur"  # blur, pixelate, silhouette
    BLUR_KERNEL_SIZE: int = 15  # Blur kernel size (odd number)
    PIXELATE_BLOCKS: int = 10  # Number of pixelation blocks
    FACE_PADDING: float = 0.3  # Padding around face bbox (30%)
    BODY_ANONYMIZE: bool =False # Anonymize entire body (not just face)

    # ==================== Zone Detection ====================
    ENABLE_ZONE_DETECTION: bool = True
    ZONE_ALERT_COOLDOWN: int = 60  # Cooldown between alerts (seconds)
    ZONE_MIN_DETECTION_TIME: float = 2.0  # Min time in zone to trigger (seconds)
    DEFAULT_ZONES: List[dict] = Field(
        default_factory=list
    )  # Default zones (empty = disabled)

    # ==================== Alerts ====================
    ENABLE_ALERTS: bool = True
    ALERT_EMAIL: str = "ALERT_EMAIL"
    ALERT_SCHEDULE: str = "0-24"
    ALERT_SCHEDULE_DAYS: str = "0-6"

    # Email SMTP settings
    SMTP_HOST: str = "SMTP_HOST"
    SMTP_PORT: int = 587
    SMTP_USER: str = "SMTP_USER"
    SMTP_PASSWORD: str = "SMTP_PASSWORD"
    SMTP_USE_TLS: bool = True
    EMAIL_FROM: str = "EMAIL_FROM"


    # ==================== Database ====================
    DATABASE_URL : str = f"sqlite+aiosqlite:///{BASE_DIR}/data/events.db"
    DATABASE_ECHO: bool = False  # Log SQL queries

    # Data retention
    EVENT_RETENTION_DAYS: int = 7  # Auto-delete events older than N days
    MAX_EVENTS_PER_QUERY: int = 1000

    # ==================== Privacy ====================
    STORE_FACE_IMAGES: bool = False  # NEVER store face images
    STORE_FRAME_SNAPSHOTS: bool = True  # Store anonymized snapshots
    LOG_DETECTIONS: bool = True  # Log detection events to DB
    ANONYMIZE_BEFORE_STORAGE: bool = True  # Always anonymize before saving

    # ==================== Performance ====================
    MAX_FRAME_QUEUE_SIZE: int = 10  # Max frames in processing queue
    WEBSOCKET_FPS: int = 3  # Target FPS for WebSocket streaming
    ENABLE_FRAME_COMPRESSION: bool = True  # Compress frames for WebSocket
    JPEG_QUALITY: int = 60  # JPEG quality (1-100)

    # ==================== Logging ====================
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_TO_FILE: bool = True
    LOG_FILE: str = "logs/app.log"
    LOG_ROTATION: str = "10 MB"  # Rotate logs at 10 MB
    LOG_RETENTION: str = "7 days"  # Keep logs for 7 days

    # ==================== CORS ====================
    CORS_ORIGINS: List[str] = [
        "http://localhost:8080",
        "http://localhost:3000",
        "http://127.0.0.1:8080",
        "http://127.0.0.1:3000",
    ]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]

    # ==================== Validators ====================

    @field_validator("BLUR_KERNEL_SIZE")
    def validate_blur_kernel(cls, v):
        """Ensure blur kernel size is odd."""
        if v % 2 == 0:
            raise ValueError("Blur kernel size must be odd")
        return v

    @field_validator("ANONYMIZATION_MODE")
    def validate_anonymization_mode(cls, v):
        """Validate anonymization mode."""
        valid_modes = ["blur", "pixelate", "silhouette", "none"]
        if v not in valid_modes:
            raise ValueError(f"Invalid anonymization mode. Choose from: {valid_modes}")
        return v

    @field_validator("DETECTION_CONFIDENCE", "FACE_CONFIDENCE")
    def validate_confidence(cls, v):
        """Ensure confidence thresholds are in [0, 1]."""
        if not 0 <= v <= 1:
            raise ValueError("Confidence must be between 0 and 1")
        return v

    @field_validator("SKIP_FRAMES")
    def validate_skip_frames(cls, v):
        """Ensure skip frames is at least 1."""
        if v < 1:
            raise ValueError("SKIP_FRAMES must be at least 1")
        return v

    # ==================== Methods ====================

    def create_directories(self):
        """Create necessary directories if they don't exist."""
        for path in [self.MODELS_DIR, self.DATA_DIR, self.LOGS_DIR]:
            path.mkdir(parents=True, exist_ok=True)

    def get_model_path(self, model_type: str = "person") -> Path:
        """
        Get full path to model file.

        Args:
            model_type: Type of model (person or face)

        Returns:
            Path object to model file
        """
        if model_type == "person":
            path = self.PERSON_MODEL_PATH
            if self.PERSON_MODEL_QUANTIZED:
                path = path.replace(".onnx", "_int8.onnx")
                path = path.replace(".torchscript", "_int8.torchscript")
        else:
            path = self.FACE_MODEL_PATH
            if self.FACE_MODEL_QUANTIZED:
                path = path.replace(".onnx", "_int8.onnx")
                path = path.replace(".torchscript", "_int8.torchscript")

        # Make absolute path
        if not Path(path).is_absolute():
            path = self.BASE_DIR / path

        return Path(path)

    def is_alert_time(self) -> bool:
        """
        Check if current time is within alert schedule.

        Returns:
            True if alerts should be sent
        """
        from datetime import datetime

        now = datetime.now()
        current_hour = now.hour
        current_day = now.weekday()

        # Parse hour schedule (e.g., "0-24" or "9-17")
        if "-" in self.ALERT_SCHEDULE:
            start_hour, end_hour = map(int, self.ALERT_SCHEDULE.split("-"))
            hour_ok = start_hour <= current_hour < end_hour
        else:
            hour_ok = True

        # Parse day schedule (e.g., "0-6" or "0-4" for weekdays)
        if "-" in self.ALERT_SCHEDULE_DAYS:
            start_day, end_day = map(int, self.ALERT_SCHEDULE_DAYS.split("-"))
            day_ok = start_day <= current_day <= end_day
        else:
            day_ok = True

        return hour_ok and day_ok

    class Config:
        """Pydantic config."""

        env_file = PROJECT_ROOT / ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

# Global settings instance
settings = Settings()

# Create necessary directories on import
settings.create_directories()


# ==================== Helper Functions ====================


def get_settings() -> Settings:
    """
    Get application settings.

    Returns:
        Settings instance
    """
    return settings


def update_setting(key: str, value) -> None:
    """
    Update a setting value at runtime.

    Args:
        key: Setting key
        value: New value
    """
    if hasattr(settings, key):
        setattr(settings, key, value)
    else:
        raise KeyError(f"Setting '{key}' does not exist")


if __name__ == "__main__":
    # Print current settings
    print("Current Settings:")
    print("=" * 60)
    for key, value in settings.model_dump().items():
        print(f"{key}: {value}")
