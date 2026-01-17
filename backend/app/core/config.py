from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from functools import lru_cache

class Settings(BaseSettings):
    """Application configuration settings"""
    
    # Application
    APP_NAME: str = "ALPR Vehicle Tracking System"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    RELOAD: bool = True
    
    # Database
    DATABASE_URL: str
    DB_ECHO: bool = False
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    CORS_ORIGINS: str = "http://localhost:3000"
    
    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
    
    # Camera Configuration
    CAMERA_URL: str
    CAMERA_ID: str = "camera_001"
    FRAME_SKIP: int = 2
    STREAM_RECONNECT_DELAY: int = 5
    
    # ALPR Configuration
    YOLO_MODEL_PATH: str = "./ml_models/yolo/yolov8n.pt"
    YOLO_CONFIDENCE_THRESHOLD: float = 0.5
    YOLO_IOU_THRESHOLD: float = 0.45
    OCR_LANGUAGES: str = "en"
    OCR_GPU: bool = True
    OCR_CONFIDENCE_THRESHOLD: float = 0.6
    
    @property
    def ocr_languages_list(self) -> List[str]:
        return [lang.strip() for lang in self.OCR_LANGUAGES.split(",")]
    
    # Detection Zones (normalized coordinates)
    ENTRY_ZONE: str = "0.1,0.4,0.4,0.6"
    EXIT_ZONE: str = "0.6,0.4,0.9,0.6"
    
    @property
    def entry_zone_coords(self) -> tuple:
        coords = [float(x) for x in self.ENTRY_ZONE.split(",")]
        return tuple(coords)
    
    @property
    def exit_zone_coords(self) -> tuple:
        coords = [float(x) for x in self.EXIT_ZONE.split(",")]
        return tuple(coords)
    
    # Storage
    IMAGES_STORAGE_PATH: str = "./storage/images"
    LOGS_STORAGE_PATH: str = "./storage/logs"
    MAX_IMAGE_AGE_DAYS: int = 30
    
    # Processing
    MAX_WORKERS: int = 4
    BATCH_SIZE: int = 1
    ENABLE_GPU: bool = True
    DETECTION_COOLDOWN: int = 5
    
    # WebSocket
    WS_PING_INTERVAL: int = 25
    WS_PING_TIMEOUT: int = 60
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "./storage/logs/app.log"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()