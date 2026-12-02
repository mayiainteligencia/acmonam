import os
from pathlib import Path

DB_URL = os.getenv("DB_URL", "postgresql://monitortel:monitortel@postgres:5432/monitortel")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
CHANNELS_FILE = os.getenv("CHANNELS_FILE", "channels.yml")
SEGMENT_SECONDS = int(os.getenv("SEGMENT_SECONDS", "120"))
RETENTION_DAYS = int(os.getenv("RETENTION_DAYS", "7"))
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")
YOLO_MODEL = os.getenv("YOLO_MODEL", "/models/yolov8n.pt")
VISION_FPS = float(os.getenv("VISION_FPS", "1"))
