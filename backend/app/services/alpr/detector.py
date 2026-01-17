import cv2
import numpy as np
from typing import List, Tuple, Optional
from ultralytics import YOLO
from loguru import logger
from app.core.config import settings


class VehicleDetector:
    """
    Detects vehicles in video frames using YOLOv8
    """
    
    VEHICLE_CLASSES = {
        2: 'car',
        3: 'motorcycle', 
        5: 'bus',
        7: 'truck'
    }
    
    def __init__(self, model_path: Optional[str] = None, confidence_threshold: Optional[float] = None):
        """
        Initialize YOLO detector
        
        Args:
            model_path: Path to YOLO model weights
            confidence_threshold: Minimum confidence for detections
        """
        self.model_path = model_path or settings.YOLO_MODEL_PATH
        self.confidence_threshold = confidence_threshold or settings.YOLO_CONFIDENCE_THRESHOLD
        self.model: Optional[YOLO] = None
        self.device = 'cuda' if settings.ENABLE_GPU else 'cpu'
        
        logger.info(f"Initializing VehicleDetector - Device: {self.device}")
        self._load_model()
    
    def _load_model(self):
        """Load YOLO model"""
        try:
            self.model = YOLO(self.model_path)
            
            # Move model to GPU if available
            if self.device == 'cpu':
                self.model.to(self.device)
                logger.success("YOLO model loaded on GPU")
            else:
                logger.info("YOLO model loaded on CPU")
                
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise
    
    def detect_vehicles(self, frame: np.ndarray) -> List[dict]:
        """
        Detect vehicles in a frame
        
        Args:
            frame: Input frame (BGR format)
        
        Returns:
            List[dict]: List of detected vehicles with bounding boxes
        """
        if self.model is None:
            logger.error("Model not loaded")
            return []
        
        try:
            results = self.model(
                frame,
                conf=self.confidence_threshold,
                iou=settings.YOLO_IOU_THRESHOLD,
                verbose=False
            )
            
            detections = []
            
            for result in results:
                boxes = result.boxes
                
                for box in boxes:
                    class_id = int(box.cls[0])
                    
                    if class_id in self.VEHICLE_CLASSES:
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf[0])
                        
                        detection = {
                            'class_id': class_id,
                            'class_name': self.VEHICLE_CLASSES[class_id],
                            'confidence': confidence,
                            'bbox': {
                                'x1': int(x1),
                                'y1': int(y1),
                                'x2': int(x2),
                                'y2': int(y2)
                            },
                            'center': {
                                'x': int((x1 + x2) / 2),
                                'y': int((y1 + y2) / 2)
                            }
                        }
                        
                        detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error during vehicle detection: {e}")
            return []
    
    def crop_vehicle(self, frame: np.ndarray, bbox: dict, padding: int = 10) -> np.ndarray:
        """
        Crop vehicle region from frame with optional padding
        
        Args:
            frame: Input frame
            bbox: Bounding box dictionary with x1, y1, x2, y2
            padding: Additional padding around bbox
        
        Returns:
            np.ndarray: Cropped vehicle image
        """
        h, w = frame.shape[:2]
        
        x1 = max(0, bbox['x1'] - padding)
        y1 = max(0, bbox['y1'] - padding)
        x2 = min(w, bbox['x2'] + padding)
        y2 = min(h, bbox['y2'] + padding)
        
        cropped = frame[y1:y2, x1:x2]
        return cropped
    
    def draw_detections(self, frame: np.ndarray, detections: List[dict]) -> np.ndarray:
        """
        Draw bounding boxes on frame for visualization
        
        Args:
            frame: Input frame
            detections: List of detection dictionaries
        
        Returns:
            np.ndarray: Frame with drawn detections
        """
        output = frame.copy()
        
        for det in detections:
            bbox = det['bbox']
            
            cv2.rectangle(
                output,
                (bbox['x1'], bbox['y1']),
                (bbox['x2'], bbox['y2']),
                (0, 255, 0),
                2
            )
            
            label = f"{det['class_name']}: {det['confidence']:.2f}"
            cv2.putText(
                output,
                label,
                (bbox['x1'], bbox['y1'] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )
            
            center = det['center']
            cv2.circle(output, (center['x'], center['y']), 5, (0, 0, 255), -1)
        
        return output
    
    def is_in_zone(self, center: dict, zone_coords: Tuple[float, float, float, float], 
                   frame_width: int, frame_height: int) -> bool:
        """
        Check if vehicle center is within a detection zone
        
        Args:
            center: Center point {x, y}
            zone_coords: Normalized zone coordinates (x1, y1, x2, y2) in range 0-1
            frame_width: Frame width in pixels
            frame_height: Frame height in pixels
        
        Returns:
            bool: True if center is in zone
        """
        x1 = int(zone_coords[0] * frame_width)
        y1 = int(zone_coords[1] * frame_height)
        x2 = int(zone_coords[2] * frame_width)
        y2 = int(zone_coords[3] * frame_height)
        
        return (x1 <= center['x'] <= x2 and y1 <= center['y'] <= y2)
    
    def draw_zone(self, frame: np.ndarray, zone_coords: Tuple[float, float, float, float],
                  color: Tuple[int, int, int] = (255, 0, 0), label: str = "") -> np.ndarray:
        """
        Draw detection zone on frame
        
        Args:
            frame: Input frame
            zone_coords: Normalized zone coordinates (x1, y1, x2, y2)
            color: BGR color tuple
            label: Zone label text
        
        Returns:
            np.ndarray: Frame with drawn zone
        """
        h, w = frame.shape[:2]
        
        x1 = int(zone_coords[0] * w)
        y1 = int(zone_coords[1] * h)
        x2 = int(zone_coords[2] * w)
        y2 = int(zone_coords[3] * h)
        
        overlay = frame.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
        frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
        
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        
        if label:
            cv2.putText(frame, label, (x1 + 10, y1 + 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        
        return frame