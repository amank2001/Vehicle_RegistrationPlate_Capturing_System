import asyncio
from datetime import datetime
from sqlalchemy import func, and_
from loguru import logger

from app.core.database import SessionLocal
from app.models.vehicle import VehicleLog, VehicleSession
from app.services.websocket.manager import get_ws_manager


class StatsBroadcaster:
    """
    Broadcasts real-time statistics to connected clients
    Runs in background and updates stats periodically
    """
    
    def __init__(self, update_interval: int = 5):
        """
        Initialize stats broadcaster
        
        Args:
            update_interval: Seconds between stats updates
        """
        self.update_interval = update_interval
        self.is_running = False
        self.task = None
        
        logger.info(f"Stats Broadcaster initialized - Update interval: {update_interval}s")
    
    async def broadcast_stats(self):
        """Fetch and broadcast current statistics"""
        db = SessionLocal()
        
        try:
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            total_vehicles_today = db.query(
                func.count(func.distinct(VehicleLog.license_plate))
            ).filter(
                VehicleLog.timestamp >= today_start
            ).scalar() or 0
            
            active_sessions = db.query(
                func.count(VehicleSession.id)
            ).filter(
                VehicleSession.status == 'ACTIVE'
            ).scalar() or 0
            
            total_entries_today = db.query(
                func.count(VehicleLog.id)
            ).filter(
                and_(
                    VehicleLog.timestamp >= today_start,
                    VehicleLog.event_type == 'ENTRY'
                )
            ).scalar() or 0
            
            total_exits_today = db.query(
                func.count(VehicleLog.id)
            ).filter(
                and_(
                    VehicleLog.timestamp >= today_start,
                    VehicleLog.event_type == 'EXIT'
                )
            ).scalar() or 0
            
            avg_duration = db.query(
                func.avg(VehicleSession.duration_minutes)
            ).filter(
                and_(
                    VehicleSession.entry_time >= today_start,
                    VehicleSession.status == 'COMPLETED'
                )
            ).scalar()
            
            stats_data = {
                'total_vehicles_today': total_vehicles_today,
                'active_sessions': active_sessions,
                'total_entries_today': total_entries_today,
                'total_exits_today': total_exits_today,
                'average_duration_minutes': float(avg_duration) if avg_duration else None,
                'timestamp': datetime.now().isoformat()
            }
            
            ws_manager = get_ws_manager()
            if ws_manager:
                await ws_manager.emit_stats_update(stats_data)
                logger.debug("Stats broadcasted successfully")
            
        except Exception as e:
            logger.error(f"Error broadcasting stats: {e}")
        finally:
            db.close()
    
    async def run(self):
        """Run stats broadcaster loop"""
        logger.info("Stats broadcaster started")
        self.is_running = True
        
        while self.is_running:
            await self.broadcast_stats()
            await asyncio.sleep(self.update_interval)
        
        logger.info("Stats broadcaster stopped")
    
    async def start(self):
        """Start broadcasting"""
        if self.is_running:
            logger.warning("Stats broadcaster already running")
            return
        
        self.task = asyncio.create_task(self.run())
        logger.info("Stats broadcaster task created")
    
    async def stop(self):
        """Stop broadcasting"""
        if not self.is_running:
            logger.warning("Stats broadcaster not running")
            return
        
        self.is_running = False
        
        if self.task and not self.task.done():
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        logger.info("Stats broadcaster stopped")


stats_broadcaster = StatsBroadcaster(update_interval=10)