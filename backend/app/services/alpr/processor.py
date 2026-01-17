import cv2
import numpy as np
from typing import Optional, Callable
from datetime import datetime
import os
from pathlib import Path
from loguru import logger

from app.services.video.stream_handler import VideoStreamHandler
from app.services.alpr.detector import VehicleDetector
from app.services.alpr.ocr_engine import OCREngine
from app.services.alpr.direction_detector import DirectionDetector
from app.core.config import settings


class ALPRProcessor:
    """
    Main ALPR processor that orchestrates all components
    Processes video stream, detects vehicles, recognizes plates, and determines direction
    """
    
    def __init__(self, on_detection_callback: Optional[Callable] = None):
        """
        Initialize ALPR processor
        
        Args:
            on_detection_callback: Function called when vehicle is detected
                                  Signature: callback(license_plate, event_type, confidence, image_path)
        """
        self.stream_handler = VideoStreamHandler()
        self.vehicle_detector = VehicleDetector()
        self.ocr_engine = OCREngine()
        self.direction_detector = DirectionDetector()
        
        self.on_detection_callback = on_detection_callback
        self.is_processing = False
        self.frame_count = 0
        
        Path(settings.IMAGES_STORAGE_PATH).mkdir(parents=True, exist_ok=True)
        
        logger.info("ALPR Processor initialized")
    
    def save_detection_image(self, frame: np.ndarray, license_plate: str, 
                            event_type: str) -> str:
        """
        Save detection image to storage
        
        Args:
            frame: Frame containing the detection
            license_plate: Detected license plate
            event_type: 'ENTRY' or 'EXIT'
        
        Returns:
            str: Relative path to saved image
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{license_plate}_{event_type}_{timestamp}.jpg"
            filepath = os.path.join(settings.IMAGES_STORAGE_PATH, filename)
            
            cv2.imwrite(filepath, frame)
            
            # Return relative path for database
            relative_path = os.path.join("images", filename)
            logger.debug(f"Saved detection image: {relative_path}")
            
            return relative_path
            
        except Exception as e:
            logger.error(f"Error saving detection image: {e}")
            return ""
    
    def process_frame(self, frame: np.ndarray) -> dict:
        """
        Process a single frame
        
        Args:
            frame: Input frame
        
        Returns:
            dict: Processing results
        """
        results = {
            'detections': [],
            'frame_with_viz': frame.copy()
        }
        
        # Get frame dimensions
        frame_height, frame_width = frame.shape[:2]
        
        results['frame_with_viz'] = self.vehicle_detector.draw_zone(
            results['frame_with_viz'],
            settings.entry_zone_coords,
            color=(0, 255, 0),
            label="ENTRY ZONE"
        )
        results['frame_with_viz'] = self.vehicle_detector.draw_zone(
            results['frame_with_viz'],
            settings.exit_zone_coords,
            color=(0, 0, 255),
            label="EXIT ZONE"
        )
        
        vehicles = self.vehicle_detector.detect_vehicles(frame)
        
        if not vehicles:
            return results
        
        results['frame_with_viz'] = self.vehicle_detector.draw_detections(
            results['frame_with_viz'],
            vehicles
        )
        
        for vehicle in vehicles:
            # Check if vehicle is in entry or exit zone
            zone = self.direction_detector.get_zone_from_position(
                vehicle['center'],
                frame_width,
                frame_height
            )
            
            if zone == 'none':
                continue
            
            # Generate vehicle ID based on position (temporary tracking)
            vehicle_id = f"{vehicle['center']['x']}_{vehicle['center']['y']}"
            
            self.direction_detector.update_track(
                vehicle_id,
                vehicle['center'],
                zone,
                datetime.now()
            )
            
            direction = self.direction_detector.determine_direction(vehicle_id, zone)
            
            if direction is None:
                continue
            
            vehicle_crop = self.vehicle_detector.crop_vehicle(frame, vehicle['bbox'])
            
            license_plate, confidence, plate_image = self.ocr_engine.recognize_plate(vehicle_crop)
            
            if not license_plate:
                continue
            
            if self.direction_detector.is_cooldown_active(license_plate, direction):
                continue
            
            image_path = self.save_detection_image(vehicle_crop, license_plate, direction)
            
            self.direction_detector.record_detection(license_plate, direction)
            
            detection_result = {
                'license_plate': license_plate,
                'event_type': direction,
                'confidence': confidence,
                'timestamp': datetime.now(),
                'image_path': image_path,
                'camera_id': settings.CAMERA_ID,
                'vehicle_type': vehicle['class_name']
            }
            
            results['detections'].append(detection_result)
            
            if self.on_detection_callback:
                try:
                    self.on_detection_callback(
                        license_plate,
                        direction,
                        confidence,
                        image_path
                    )
                except Exception as e:
                    logger.error(f"Error in detection callback: {e}")
            
            logger.success(f"Detected: {license_plate} - {direction} (confidence: {confidence:.2f})")
        
        return results
    
    def start(self):
        """Start ALPR processing"""
        logger.info("Starting ALPR processor...")
        
        # Connect to stream
        if not self.stream_handler.connect():
            logger.error("Failed to connect to video stream")
            return False
        
        self.is_processing = True
        logger.success("ALPR processor started")
        
        try:
            while self.is_processing:
                frame = self.stream_handler.get_frame(skip_frames=settings.FRAME_SKIP)
                
                if frame is None:
                    logger.warning("Failed to read frame, attempting reconnect...")
                    if not self.stream_handler.reconnect():
                        logger.error("Failed to reconnect to stream")
                        break
                    continue
                
                results = self.process_frame(frame)
                
                self.frame_count += 1
                
                if self.frame_count % 1000 == 0:
                    self.direction_detector.cleanup_old_tracks()
                    logger.info(f"Processed {self.frame_count} frames")
                
        except KeyboardInterrupt:
            logger.info("ALPR processor stopped by user")
        except Exception as e:
            logger.error(f"Error in ALPR processor: {e}")
        finally:
            self.stop()
        
        return True
    
    def stop(self):
        """Stop ALPR processing"""
        logger.info("Stopping ALPR processor...")
        self.is_processing = False
        self.stream_handler.disconnect()
        logger.info("ALPR processor stopped")
    
    def get_status(self) -> dict:
        """
        Get current processor status
        
        Returns:
            dict: Status information
        """
        return {
            'is_processing': self.is_processing,
            'frames_processed': self.frame_count,
            'stream_info': self.stream_handler.get_stream_info(),
            'tracking_stats': self.direction_detector.get_tracking_stats()
        }