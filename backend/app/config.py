import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # App settings
    APP_NAME: str = "Terrafang"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./wildlife_incidents.db"

    # === Detection Model Settings ===
    # Primary: Microsoft MegaDetector V5A (auto-downloads, trained on millions of images)
    # Secondary: YOLOv8s for species detection (best speed/accuracy balance)
    # Options: yolov8n.pt (fastest), yolov8s.pt (recommended), yolov8m.pt, yolov8l.pt, yolov8x.pt (slowest)
    YOLO_MODEL_PATH: str = "yolov8x.pt"   # 68M params, most accurate
    CONFIDENCE_THRESHOLD: float = 0.40    # Detection confidence threshold

    # === Fire & Smoke Detection (YOLOv11) ===
    # Trained on 21,527 images from Kaggle Smoke & Fire Detection dataset
    # Classes: 0 = smoke, 1 = fire | mAP@0.5 = 0.606, F1 = 0.61, ~50 FPS
    FIRE_SMOKE_MODEL_PATH: str = "./models/fire-smoke.pt"
    FIRE_SMOKE_CONFIDENCE_THRESHOLD: float = 0.35  # Lower threshold for safety-critical fire detection
    FIRE_SMOKE_ENABLED: bool = True  # Enable/disable fire & smoke detection

    # Legacy paths (kept for backward compatibility)
    ANOMALY_DAY_MODEL_PATH: str = "./models/day-wildlife.pt"
    ANOMALY_NIGHT_MODEL_PATH: str = "./models/night-thermal.pt"
    ANOMALY_MODELS_ENABLED: bool = False  # Disabled - using MegaDetector now

    # Custom model - 45 wildlife classes from trained model
    CUSTOM_MODEL_CLASSES: list = [
        "antelope", "bear", "cheetah", "chimpanzee", "coyote", "crocodile", "deer",
        "elephant", "flamingo", "fox", "giraffe", "gorilla", "hedgehog",
        "hippopotamus", "hornbill", "horse", "hummingbird", "hyena", "kangaroo",
        "koala", "leopard", "lion", "meerkat", "mole", "monkey", "moose",
        "okapi", "orangutan", "ostrich", "otter", "panda", "pelecaniformes",
        "porcupine", "raccoon", "reindeer", "rhino", "rhinoceros", "snake",
        "squirrel", "swan", "tiger", "turkey", "wolf", "woodpecker", "zebra"
    ]

    # Threat levels for all 46 classes
    CUSTOM_THREAT_LEVELS: dict = {
        # Critical - highly dangerous predators / large animals
        "tiger": "critical",
        "lion": "critical",
        "elephant": "critical",
        "leopard": "critical",
        "crocodile": "critical",
        "hippopotamus": "critical",
        "rhino": "critical",
        "rhinoceros": "critical",
        "bear": "critical",
        "cheetah": "critical",
        # High - dangerous or aggressive animals
        "wolf": "high",
        "hyena": "high",
        "gorilla": "high",
        "snake": "high",
        "coyote": "high",
        "moose": "high",
        "wild boar": "high",
        # Medium - moderately risky animals
        "fox": "medium",
        "monkey": "medium",
        "porcupine": "medium",
        "kangaroo": "medium",
        "deer": "medium",
        "orangutan": "medium",
        "raccoon": "medium",
        "antelope": "medium",
        "horse": "medium",
        # Low - generally non-threatening
        "giraffe": "low",
        "zebra": "low",
        "flamingo": "low",
        "swan": "low",
        "ostrich": "low",
        "koala": "low",
        "panda": "low",
        "meerkat": "low",
        "hedgehog": "low",
        "otter": "low",
        "okapi": "low",
        "reindeer": "low",
        "squirrel": "low",
        "mole": "low",
        "hummingbird": "low",
        "hornbill": "low",
        "woodpecker": "low",
        "pelecaniformes": "low",
        "turkey": "low",
        # Poacher/Trespasser detection - human in wildlife area = potential poacher
        "human": "critical",
        "poacher": "critical",
        "chimpanzee": "medium",
    }

    # Poacher detection (uses the day/night model's "person" class)
    POACHER_DETECTION_ENABLED: bool = True
    VEHICLE_DETECTION_ENABLED: bool = True
    FIRE_DETECTION_ENABLED: bool = True

    # Day/Night auto-switch settings (uses time-of-day)
    DAY_NIGHT_AUTO_SWITCH: bool = True
    DAY_START_HOUR: int = 6     # 6 AM - day mode starts
    NIGHT_START_HOUR: int = 18  # 6 PM - night mode starts
    NIGHT_CONFIDENCE_THRESHOLD: float = 0.40  # Lower threshold for night (thermal cameras)
    DAY_CONFIDENCE_THRESHOLD: float = 0.60    # Standard threshold for day

    # Anomaly threat levels
    ANOMALY_THREAT_LEVELS: dict = {
        "vehicle": "high",
        "fire": "critical",
        "smoke": "high",
    }

    # Animals that trigger immediate alerts
    ALERT_ANIMALS: list = [
        "tiger", "elephant", "leopard", "lion", "bear", "cheetah",
        "crocodile", "hippopotamus", "rhino", "rhinoceros", "wolf",
        "hyena", "snake", "gorilla", "coyote", "poacher", "human",
        "vehicle", "fire", "smoke"
    ]

    # Dangerous animals list (used for alert triggering)
    DANGEROUS_ANIMALS: list = [
        "bear", "elephant", "tiger", "lion", "leopard", "wolf",
        "wild boar", "snake", "crocodile", "hyena", "rhino",
        "buffalo", "deer", "monkey", "dog", "gorilla", "cheetah",
        "hippopotamus", "rhinoceros", "coyote"
    ]

    # YOLO COCO class mapping to wildlife categories (fallback mode only)
    COCO_WILDLIFE_MAP: dict = {
        "bear": "bear",
        "elephant": "elephant",
        "zebra": "zebra",
        "giraffe": "giraffe",
        "horse": "wild_horse",
        "cow": "wild_buffalo",
        "dog": "wild_dog",
        "cat": "wild_cat",
        "bird": "bird",
        "sheep": "sheep",
    }

    # ByteTrack tracking settings
    TRACK_HIGH_THRESH: float = 0.5
    TRACK_LOW_THRESH: float = 0.1
    NEW_TRACK_THRESH: float = 0.6
    TRACK_BUFFER: int = 30
    MATCH_THRESH: float = 0.8

    # Detection accuracy settings (from HECMS approach)
    # Consecutive detection confirmation: only count a detection as real
    # if the same species is detected N times in a row (reduces false positives)
    DETECTION_CONFIRMATION_FRAMES: int = 3  # Must detect 3 times before confirming
    # Image preprocessing for better detection
    PREPROCESS_BRIGHTNESS: float = 1.2  # Brightness multiplier (1.0 = no change, >1 = brighter)
    PREPROCESS_CONTRAST: float = 1.1    # Contrast multiplier
    PREPROCESS_NIGHT_BRIGHTNESS: float = 1.5  # Higher brightness boost for night footage

    # Alert cooldown (seconds) - prevents SMS spam
    ALERT_COOLDOWN_SECONDS: int = 30

    # Detection clip buffer (seconds) - saves N seconds of video around detection
    CLIP_BUFFER_SECONDS: int = 5

    # GPS coordinates for camera location (configurable per deployment)
    GPS_LATITUDE: str = ""
    GPS_LONGITUDE: str = ""

    # OpenWeatherMap API Key (FREE — for fire spread predictions)
    # Sign up: https://openweathermap.org/api (1000 calls/day free)
    OPENWEATHER_API_KEY: str = ""

    # Training settings
    TRAINING_EPOCHS: int = 100
    TRAINING_IMG_SIZE: int = 640
    TRAINING_BATCH: int = 16
    ROBOFLOW_API_KEY: str = ""
    ROBOFLOW_WORKSPACE: str = ""
    ROBOFLOW_PROJECT: str = ""
    ROBOFLOW_VERSION: int = 1

    # Twilio settings (OPTIONAL — paid service)
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""
    ALERT_RECIPIENTS: str = ""  # Comma-separated phone numbers

    # === Email Alerts via Gmail SMTP (FREE — unlimited) ===
    # Setup: Enable 2FA on Gmail → Generate App Password at https://myaccount.google.com/apppasswords
    EMAIL_ENABLED: bool = True
    EMAIL_SMTP_HOST: str = "smtp.gmail.com"
    EMAIL_SMTP_PORT: int = 587
    EMAIL_SENDER: str = ""           # Your Gmail address (e.g. yourname@gmail.com)
    EMAIL_PASSWORD: str = ""         # Gmail App Password (NOT your regular password)
    EMAIL_RECIPIENTS: str = ""       # Comma-separated recipient emails

    @property
    def alert_recipients_list(self) -> list:
        """Parse comma-separated recipients into a list."""
        if not self.ALERT_RECIPIENTS:
            return []
        return [r.strip() for r in self.ALERT_RECIPIENTS.split(",") if r.strip()]

    # Google Gemini settings
    GEMINI_API_KEY: str = ""

    # Upload settings
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 500 * 1024 * 1024  # 500MB

    # Model directory
    MODELS_DIR: str = "./models"

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()

# Model info
print(f"[CONFIG] Day model: {settings.ANOMALY_DAY_MODEL_PATH}")
print(f"[CONFIG] Night model: {settings.ANOMALY_NIGHT_MODEL_PATH}")

# Ensure directories exist
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(f"{settings.UPLOAD_DIR}/frames", exist_ok=True)
os.makedirs(f"{settings.UPLOAD_DIR}/detections", exist_ok=True)
os.makedirs(f"{settings.UPLOAD_DIR}/clips", exist_ok=True)
os.makedirs(settings.MODELS_DIR, exist_ok=True)
os.makedirs("./logs", exist_ok=True)
