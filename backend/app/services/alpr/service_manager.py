import asyncio
from typing import Optional
from datetime import datetime
from loguru import logger
from sqlalchemy.orm import Session

from app.services.alpr.processor import ALPRProcessor
from app.core.database import SessionLocal
from app.models.vehicle import Vehicle, VehicleLog, VehicleSession
from app.schemas.vehicle import VehicleLogCreate, VehicleSessionCreate
from app.services.websocket.manager import get_ws_manager


class ALPRServiceManager:
    """
    Manages ALPR service lifecycle and database integration
    Runs ALPR processor in background and handles database operations
    """
    
    def __init__(self):
        self.processor: Optional[ALPRProcessor] = None
        self.task: Optional[asyncio.Task] = None
        self.is_running = False
        
        logger.info("ALPR Service Manager initialized")
    
    async def on_vehicle_detected(self, license_plate: str, event_type: str, 
                           confidence: float, image_path: str):
        """
        Callback function when vehicle is detected
        Handles database operations
        
        Args:
            license_plate: Detected license plate
            event_type: 'ENTRY' or 'EXIT'
            confidence: OCR confidence score
            image_path: Path to saved image
        """
        db = SessionLocal()
        
        try:
            vehicle = db.query(Vehicle).filter(
                Vehicle.license_plate == license_plate
            ).first()
            
            if not vehicle:
                vehicle = Vehicle(license_plate=license_plate)
                db.add(vehicle)
                db.commit()
                logger.info(f"New vehicle registered: {license_plate}")
            else:
                vehicle.last_seen = datetime.now()
                db.commit()
            
            log = VehicleLog(
                license_plate=license_plate,
                event_type=event_type,
                confidence=confidence,
                image_path=image_path,
                camera_id=self.processor.stream_handler.stream_url if self.processor else "unknown"
            )
            db.add(log)
            db.commit()
            
            if event_type == 'ENTRY':
                active_session = db.query(VehicleSession).filter(
                    VehicleSession.license_plate == license_plate,
                    VehicleSession.status == 'ACTIVE'
                ).first()
                
                if not active_session:
                    session = VehicleSession(
                        license_plate=license_plate,
                        entry_time=datetime.now(),
                        status='ACTIVE'
                    )
                    db.add(session)
                    db.commit()
                    logger.info(f"New session started for {license_plate}")
            
            elif event_type == 'EXIT':
                active_session = db.query(VehicleSession).filter(
                    VehicleSession.license_plate == license_plate,
                    VehicleSession.status == 'ACTIVE'
                ).first()
                
                if active_session:
                    active_session.exit_time = datetime.now()
                    duration = active_session.exit_time - active_session.entry_time
                    active_session.duration_minutes = int(duration.total_seconds() / 60)
                    active_session.status = 'COMPLETED'
                    db.commit()
                    logger.info(f"Session completed for {license_plate} - Duration: {active_session.duration_minutes} min")
            
            await self.emit_detection_event(license_plate, event_type, confidence, image_path)
            
        except Exception as e:
            logger.error(f"Error handling vehicle detection: {e}")
            db.rollback()
        finally:
            db.close()
    
    async def emit_detection_event(self, license_plate: str, event_type: str, 
                                   confidence: float, image_path: str):
        """
        Emit vehicle detection event via WebSocket
        
        Args:
            license_plate: Detected license plate
            event_type: 'ENTRY' or 'EXIT'
            confidence: OCR confidence score
            image_path: Path to saved image
        """
        ws_manager = get_ws_manager()
        
        if ws_manager:
            detection_data = {
                'license_plate': license_plate,
                'event_type': event_type,
                'confidence': confidence,
                'timestamp': datetime.now(),
                'image_path': image_path,
                'camera_id': self.processor.stream_handler.stream_url if self.processor else "unknown"
            }
            
            await ws_manager.emit_detection(detection_data)
            logger.debug(f"WebSocket event emitted for {license_plate}")
    
    async def run_processor(self):
        """Run ALPR processor in background"""
        logger.info("Starting ALPR processor in background...")
        
        self.processor = ALPRProcessor(on_detection_callback=self.on_vehicle_detected)
        
        # Run in executor to avoid blocking
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.processor.start)
    
    async def start(self):
        """Start ALPR service"""
        if self.is_running:
            logger.warning("ALPR service is already running")
            return
        
        logger.info("Starting ALPR service...")
        self.is_running = True
        
        self.task = asyncio.create_task(self.run_processor())
        
        logger.success("ALPR service started")
    
    async def stop(self):
        """Stop ALPR service"""
        if not self.is_running:
            logger.warning("ALPR service is not running")
            return
        
        logger.info("Stopping ALPR service...")
        self.is_running = False
        
        if self.processor:
            self.processor.stop()
        
        if self.task and not self.task.done():
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        logger.info("ALPR service stopped")
    
    def get_status(self) -> dict:
        """
        Get service status
        
        Returns:
            dict: Service status information
        """
        if self.processor:
            return {
                'is_running': self.is_running,
                'processor_status': self.processor.get_status()
            }
        else:
            return {
                'is_running': self.is_running,
                'processor_status': None
            }


# Global service manager instance
alpr_service_manager = ALPRServiceManager()