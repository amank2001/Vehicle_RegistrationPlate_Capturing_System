"""
Performance Monitoring for ALPR System
Tracks FPS, processing time, and system resources
"""

import time
import psutil
from collections import deque
from typing import Dict
from loguru import logger


class PerformanceMonitor:
    """Monitor system performance metrics"""
    
    def __init__(self, window_size: int = 100):
        """
        Initialize performance monitor
        
        Args:
            window_size: Number of samples to keep for averaging
        """
        self.window_size = window_size
        
        # Processing metrics
        self.frame_times = deque(maxlen=window_size)
        self.detection_times = deque(maxlen=window_size)
        self.ocr_times = deque(maxlen=window_size)
        
        # Counters
        self.total_frames = 0
        self.total_detections = 0
        self.total_plates_recognized = 0
        
        # Timestamps
        self.start_time = time.time()
        self.last_frame_time = time.time()
        
        # System resources
        self.process = psutil.Process()
        
        logger.info("Performance Monitor initialized")
    
    def start_frame(self):
        """Mark start of frame processing"""
        return time.time()
    
    def end_frame(self, start_time: float):
        """
        Mark end of frame processing
        
        Args:
            start_time: Time when frame processing started
        """
        elapsed = time.time() - start_time
        self.frame_times.append(elapsed)
        self.total_frames += 1
        self.last_frame_time = time.time()
    
    def record_detection_time(self, elapsed: float):
        """Record vehicle detection time"""
        self.detection_times.append(elapsed)
        self.total_detections += 1
    
    def record_ocr_time(self, elapsed: float):
        """Record OCR processing time"""
        self.ocr_times.append(elapsed)
        self.total_plates_recognized += 1
    
    def get_fps(self) -> float:
        """Calculate current FPS"""
        if not self.frame_times:
            return 0.0
        
        avg_time = sum(self.frame_times) / len(self.frame_times)
        return 1.0 / avg_time if avg_time > 0 else 0.0
    
    def get_average_frame_time(self) -> float:
        """Get average frame processing time in ms"""
        if not self.frame_times:
            return 0.0
        return (sum(self.frame_times) / len(self.frame_times)) * 1000
    
    def get_average_detection_time(self) -> float:
        """Get average detection time in ms"""
        if not self.detection_times:
            return 0.0
        return (sum(self.detection_times) / len(self.detection_times)) * 1000
    
    def get_average_ocr_time(self) -> float:
        """Get average OCR time in ms"""
        if not self.ocr_times:
            return 0.0
        return (sum(self.ocr_times) / len(self.ocr_times)) * 1000
    
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage"""
        try:
            return self.process.cpu_percent(interval=0.1)
        except Exception:
            return 0.0
    
    def get_memory_usage(self) -> Dict[str, float]:
        """Get memory usage in MB"""
        try:
            mem = self.process.memory_info()
            return {
                'rss_mb': mem.rss / 1024 / 1024,  # Resident Set Size
                'vms_mb': mem.vms / 1024 / 1024,  # Virtual Memory Size
            }
        except Exception:
            return {'rss_mb': 0.0, 'vms_mb': 0.0}
    
    def get_uptime(self) -> float:
        """Get uptime in seconds"""
        return time.time() - self.start_time
    
    def get_metrics(self) -> Dict:
        """
        Get all performance metrics
        
        Returns:
            Dict containing all performance data
        """
        uptime = self.get_uptime()
        
        return {
            'fps': round(self.get_fps(), 2),
            'avg_frame_time_ms': round(self.get_average_frame_time(), 2),
            'avg_detection_time_ms': round(self.get_average_detection_time(), 2),
            'avg_ocr_time_ms': round(self.get_average_ocr_time(), 2),
            'total_frames': self.total_frames,
            'total_detections': self.total_detections,
            'total_plates_recognized': self.total_plates_recognized,
            'cpu_percent': round(self.get_cpu_usage(), 2),
            'memory_mb': round(self.get_memory_usage()['rss_mb'], 2),
            'uptime_seconds': round(uptime, 2),
            'frames_per_second_overall': round(self.total_frames / uptime, 2) if uptime > 0 else 0,
        }
    
    def log_metrics(self):
        """Log current metrics"""
        metrics = self.get_metrics()
        logger.info(
            f"Performance: {metrics['fps']} FPS | "
            f"Frame: {metrics['avg_frame_time_ms']}ms | "
            f"Detection: {metrics['avg_detection_time_ms']}ms | "
            f"OCR: {metrics['avg_ocr_time_ms']}ms | "
            f"CPU: {metrics['cpu_percent']}% | "
            f"RAM: {metrics['memory_mb']}MB"
        )
    
    def reset(self):
        """Reset all metrics"""
        self.frame_times.clear()
        self.detection_times.clear()
        self.ocr_times.clear()
        self.total_frames = 0
        self.total_detections = 0
        self.total_plates_recognized = 0
        self.start_time = time.time()
        logger.info("Performance metrics reset")