from typing import Dict, Optional, List, Tuple
from datetime import datetime, timedelta
from collections import deque
from loguru import logger
from app.core.config import settings


class DirectionDetector:
    """
    Determines vehicle direction (ENTRY/EXIT) based on movement through zones
    Tracks vehicle positions over time to determine direction
    """
    
    def __init__(self, cooldown_seconds: Optional[int] = None):
        """
        Initialize direction detector
        
        Args:
            cooldown_seconds: Minimum seconds between duplicate detections
        """
        self.cooldown_seconds = cooldown_seconds or settings.DETECTION_COOLDOWN
        
        # Track vehicle positions over time
        # Format: {vehicle_id: deque([(timestamp, zone, center), ...])}
        self.vehicle_tracks: Dict[str, deque] = {}
        
        # Track last detection time for each plate
        # Format: {license_plate: (event_type, timestamp)}
        self.last_detection: Dict[str, Tuple[str, datetime]] = {}
        
        self.max_track_length = 10
        
        logger.info(f"DirectionDetector initialized - Cooldown: {self.cooldown_seconds}s")
    
    def update_track(self, vehicle_id: str, center: dict, zone: str, timestamp: datetime):
        """
        Update vehicle position tracking
        
        Args:
            vehicle_id: Unique vehicle identifier
            center: Center point {x, y}
            zone: Current zone ('entry', 'exit', or 'none')
            timestamp: Detection timestamp
        """
        if vehicle_id not in self.vehicle_tracks:
            self.vehicle_tracks[vehicle_id] = deque(maxlen=self.max_track_length)
        
        self.vehicle_tracks[vehicle_id].append({
            'timestamp': timestamp,
            'zone': zone,
            'center': center
        })
    
    def determine_direction(self, vehicle_id: str, current_zone: str) -> Optional[str]:
        """
        Determine vehicle direction based on zone transitions
        
        Args:
            vehicle_id: Unique vehicle identifier
            current_zone: Current zone vehicle is in
        
        Returns:
            Optional[str]: 'ENTRY' or 'EXIT' or None
        """
        if vehicle_id not in self.vehicle_tracks:
            return None
        
        track = self.vehicle_tracks[vehicle_id]
        
        if len(track) < 2:
            return None
        
        zones = [pos['zone'] for pos in track]
        
        # Simple zone-based logic:
        if current_zone == 'entry' and 'entry' in zones:
            return 'ENTRY'
        elif current_zone == 'exit' and 'exit' in zones:
            return 'EXIT'
        
        return None
    
    def is_cooldown_active(self, license_plate: str, event_type: str) -> bool:
        """
        Check if vehicle is in cooldown period (prevent duplicate detections)
        
        Args:
            license_plate: Vehicle license plate
            event_type: Event type ('ENTRY' or 'EXIT')
        
        Returns:
            bool: True if in cooldown period
        """
        if license_plate not in self.last_detection:
            return False
        
        last_event, last_time = self.last_detection[license_plate]
        time_since_last = (datetime.now() - last_time).total_seconds()
        
        if last_event == event_type and time_since_last < self.cooldown_seconds:
            logger.debug(f"Cooldown active for {license_plate} - {time_since_last:.1f}s since last {event_type}")
            return True
        
        return False
    
    def record_detection(self, license_plate: str, event_type: str):
        """
        Record a vehicle detection
        
        Args:
            license_plate: Vehicle license plate
            event_type: Event type ('ENTRY' or 'EXIT')
        """
        self.last_detection[license_plate] = (event_type, datetime.now())
        logger.info(f"Recorded {event_type} for {license_plate}")
    
    def get_zone_from_position(self, center: dict, frame_width: int, frame_height: int) -> str:
        """
        Determine which zone a vehicle is in based on its center position
        
        Args:
            center: Center point {x, y}
            frame_width: Frame width in pixels
            frame_height: Frame height in pixels
        
        Returns:
            str: 'entry', 'exit', or 'none'
        """
        entry_zone = settings.entry_zone_coords
        exit_zone = settings.exit_zone_coords
        
        entry_x1 = int(entry_zone[0] * frame_width)
        entry_y1 = int(entry_zone[1] * frame_height)
        entry_x2 = int(entry_zone[2] * frame_width)
        entry_y2 = int(entry_zone[3] * frame_height)
        
        exit_x1 = int(exit_zone[0] * frame_width)
        exit_y1 = int(exit_zone[1] * frame_height)
        exit_x2 = int(exit_zone[2] * frame_width)
        exit_y2 = int(exit_zone[3] * frame_height)
        
        if entry_x1 <= center['x'] <= entry_x2 and entry_y1 <= center['y'] <= entry_y2:
            return 'entry'
        
        if exit_x1 <= center['x'] <= exit_x2 and exit_y1 <= center['y'] <= exit_y2:
            return 'exit'
        
        return 'none'
    
    def cleanup_old_tracks(self, max_age_seconds: int = 300):
        """
        Remove old vehicle tracks to free memory
        
        Args:
            max_age_seconds: Maximum age of tracks to keep
        """
        current_time = datetime.now()
        vehicles_to_remove = []
        
        for vehicle_id, track in self.vehicle_tracks.items():
            if track:
                last_position = track[-1]
                age = (current_time - last_position['timestamp']).total_seconds()
                
                if age > max_age_seconds:
                    vehicles_to_remove.append(vehicle_id)
        
        for vehicle_id in vehicles_to_remove:
            del self.vehicle_tracks[vehicle_id]
            logger.debug(f"Removed old track for vehicle {vehicle_id}")
    
    def get_tracking_stats(self) -> dict:
        """
        Get current tracking statistics
        
        Returns:
            dict: Tracking statistics
        """
        return {
            'active_tracks': len(self.vehicle_tracks),
            'total_detections': len(self.last_detection),
            'cooldown_seconds': self.cooldown_seconds
        }