from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import socketio, sys
from loguru import logger
from pathlib import Path

from app.core.config import settings
from app.core.database import init_db
from app.api.routes import vehicles, logs, sessions, stats
from app.services.websocket.manager import init_ws_manager
from app.services.websocket.stats_broadcaster import stats_broadcaster
from app.core.error_handlers import register_error_handlers


logger.remove()  
logger.add(
    sys.stdout,
    level=settings.LOG_LEVEL,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>"
)
logger.add(
    settings.LOG_FILE,
    rotation="500 MB",
    retention="30 days",
    level=settings.LOG_LEVEL
)


def create_storage_dirs():
    """Create necessary storage directories"""
    Path(settings.IMAGES_STORAGE_PATH).mkdir(parents=True, exist_ok=True)
    Path(settings.LOGS_STORAGE_PATH).mkdir(parents=True, exist_ok=True)
    Path("./ml_models/yolo").mkdir(parents=True, exist_ok=True)
    logger.info("Storage directories created")


sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins=settings.cors_origins_list,
    ping_interval=settings.WS_PING_INTERVAL,
    ping_timeout=settings.WS_PING_TIMEOUT
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    create_storage_dirs()
    init_db()
    logger.info("Database initialized")
    
    await stats_broadcaster.start()
    logger.info("Stats broadcaster started")
    
    # TODO: Start video processing service
    # await start_video_processor()
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    
    await stats_broadcaster.stop()
    
    # TODO: Stop video processing service
    # await stop_video_processor()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Automatic License Plate Recognition System for Vehicle Tracking",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)


app.mount("/images", StaticFiles(directory=settings.IMAGES_STORAGE_PATH), name="images")


app.include_router(vehicles.router, prefix="/api/vehicles", tags=["Vehicles"])
app.include_router(logs.router, prefix="/api/logs", tags=["Logs"])
app.include_router(sessions.router, prefix="/api/sessions", tags=["Sessions"])
app.include_router(stats.router, prefix="/api/stats", tags=["Statistics"])

from app.api.routes import alpr_control
app.include_router(alpr_control.router, prefix="/api/alpr", tags=["ALPR Control"])

from app.api.routes import websocket_info
app.include_router(websocket_info.router, prefix="/api/ws", tags=["WebSocket"])


@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")


@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")


ws_manager = init_ws_manager(sio)


# Combine FastAPI and Socket.IO
socket_app = socketio.ASGIApp(
    sio,
    other_asgi_app=app,
    socketio_path="/ws/socket.io"
)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }


@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:socket_app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD
    )