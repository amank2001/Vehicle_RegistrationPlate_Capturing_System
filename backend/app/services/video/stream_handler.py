import cv2
import numpy as np
from typing import Optional, Tuple
import time
from loguru import logger
from app.core.config import settings


class VideoStreamHandler:
    """
    Handles video stream connection and frame extraction from IP cameras
    Supports RTSP, HTTP, and local camera sources
    """
    
    def __init__(self, stream_url: Optional[str] = None):
        """
        Initialize video stream handler
        
        Args:
            stream_url: Camera stream URL (RTSP/HTTP) or device ID (0 for webcam)
        """
        self.stream_url = stream_url or settings.CAMERA_URL
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.frame_count = 0
        self.fps = 0
        self.width = 0
        self.height = 0
        
        logger.info(f"VideoStreamHandler initialized for: {self.stream_url}")
    
    def connect(self) -> bool:
        """
        Connect to video stream
        
        Returns:
            bool: True if connection successful
        """
        try:
            # Handle local camera (integer input like 0, 1, etc.)
            if isinstance(self.stream_url, int) or self.stream_url.isdigit():
                camera_id = int(self.stream_url)
                self.cap = cv2.VideoCapture(camera_id)
                logger.info(f"Connecting to local camera {camera_id}")
            else:
                # IP camera (RTSP/HTTP)
                self.cap = cv2.VideoCapture(self.stream_url)
                logger.info(f"Connecting to IP camera: {self.stream_url}")
            
            # Set buffer size to reduce latency
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            # Check if connection is successful
            if not self.cap.isOpened():
                logger.error("Failed to open video stream")
                return False
            
            # Get stream properties
            self.fps = int(self.cap.get(cv2.CAP_PROP_FPS)) or 30
            self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            self.is_running = True
            logger.success(f"Stream connected - Resolution: {self.width}x{self.height}, FPS: {self.fps}")
            return True
            
        except Exception as e:
            logger.error(f"Error connecting to stream: {e}")
            return False
    
    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read a single frame from the stream
        
        Returns:
            Tuple[bool, Optional[np.ndarray]]: (success, frame)
        """
        if not self.is_running or self.cap is None:
            return False, None
        
        try:
            ret, frame = self.cap.read()
            
            if ret:
                self.frame_count += 1
                return True, frame
            else:
                logger.warning("Failed to read frame from stream")
                return False, None
                
        except Exception as e:
            logger.error(f"Error reading frame: {e}")
            return False, None
    
    def get_frame(self, skip_frames: int = 0) -> Optional[np.ndarray]:
        """
        Get a frame, optionally skipping frames for performance
        
        Args:
            skip_frames: Number of frames to skip (0 = no skip)
        
        Returns:
            Optional[np.ndarray]: Frame if successful, None otherwise
        """
        for _ in range(skip_frames):
            self.cap.grab()
        
        ret, frame = self.read_frame()
        return frame if ret else None
    
    def reconnect(self) -> bool:
        """
        Attempt to reconnect to the stream
        
        Returns:
            bool: True if reconnection successful
        """
        logger.info("Attempting to reconnect to stream...")
        self.disconnect()
        time.sleep(settings.STREAM_RECONNECT_DELAY)
        return self.connect()
    
    def disconnect(self):
        """Close the video stream connection"""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        
        self.is_running = False
        logger.info("Video stream disconnected")
    
    def get_stream_info(self) -> dict:
        """
        Get current stream information
        
        Returns:
            dict: Stream properties
        """
        return {
            "url": self.stream_url,
            "is_running": self.is_running,
            "fps": self.fps,
            "width": self.width,
            "height": self.height,
            "frame_count": self.frame_count
        }
    
    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.disconnect()
    
    def __del__(self):
        """Cleanup on deletion"""
        self.disconnect()