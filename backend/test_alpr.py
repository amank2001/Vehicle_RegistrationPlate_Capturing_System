"""
Test script for ALPR components
Run this to test individual components before full integration
"""

import cv2
import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.video.stream_handler import VideoStreamHandler
from app.services.alpr.detector import VehicleDetector
from app.services.alpr.ocr_engine import OCREngine
from app.core.config import settings
from loguru import logger


def test_video_stream():
    """Test video stream connection"""
    logger.info("Testing video stream connection...")
    
    stream = VideoStreamHandler()
    
    if stream.connect():
        logger.success("✓ Video stream connected successfully")
        
        # Read a few frames
        for i in range(5):
            ret, frame = stream.read_frame()
            if ret:
                logger.success(f"✓ Frame {i+1} read successfully - Shape: {frame.shape}")
            else:
                logger.error(f"✗ Failed to read frame {i+1}")
        
        stream.disconnect()
        return True
    else:
        logger.error("✗ Failed to connect to video stream")
        return False


def test_vehicle_detection():
    """Test vehicle detection"""
    logger.info("Testing vehicle detection...")
    
    # Load detector
    detector = VehicleDetector()
    logger.success("✓ Vehicle detector loaded")
    
    # Get a test frame
    stream = VideoStreamHandler()
    if not stream.connect():
        logger.error("✗ Cannot test detection without stream")
        return False
    
    ret, frame = stream.read_frame()
    stream.disconnect()
    
    if not ret:
        logger.error("✗ Failed to get test frame")
        return False
    
    # Detect vehicles
    vehicles = detector.detect_vehicles(frame)
    logger.info(f"Detected {len(vehicles)} vehicles")
    
    for i, vehicle in enumerate(vehicles):
        logger.info(f"  Vehicle {i+1}: {vehicle['class_name']} (confidence: {vehicle['confidence']:.2f})")
    
    # Save visualization
    if vehicles:
        viz_frame = detector.draw_detections(frame, vehicles)
        cv2.imwrite("test_detection.jpg", viz_frame)
        logger.success("✓ Saved detection visualization to test_detection.jpg")
    
    return True


def test_ocr():
    """Test OCR engine"""
    logger.info("Testing OCR engine...")
    
    # Load OCR
    ocr = OCREngine()
    logger.success("✓ OCR engine loaded")
    
    # Test with a sample image (you can replace with actual test image)
    logger.info("OCR engine ready. Provide a license plate image to test recognition.")
    
    return True


def test_full_pipeline():
    """Test full ALPR pipeline"""
    logger.info("Testing full ALPR pipeline...")
    
    # Initialize components
    stream = VideoStreamHandler()
    detector = VehicleDetector()
    ocr = OCREngine()
    
    if not stream.connect():
        logger.error("✗ Failed to connect to stream")
        return False
    
    logger.info("Processing 10 frames...")
    
    for i in range(10):
        ret, frame = stream.read_frame()
        
        if not ret:
            logger.warning(f"Failed to read frame {i+1}")
            continue
        
        # Detect vehicles
        vehicles = detector.detect_vehicles(frame)
        
        if vehicles:
            logger.info(f"Frame {i+1}: Found {len(vehicles)} vehicles")
            
            # Try OCR on first vehicle
            vehicle = vehicles[0]
            vehicle_crop = detector.crop_vehicle(frame, vehicle['bbox'])
            
            plate_text, confidence, plate_img = ocr.recognize_plate(vehicle_crop)
            
            if plate_text:
                logger.success(f"  ✓ Detected plate: {plate_text} (confidence: {confidence:.2f})")
            else:
                logger.info(f"  No valid plate detected")
    
    stream.disconnect()
    logger.success("✓ Full pipeline test completed")
    return True


def main():
    """Run all tests"""
    logger.info("=" * 60)
    logger.info("ALPR Component Tests")
    logger.info("=" * 60)
    
    print("\n1. Testing Video Stream...")
    test_video_stream()
    
    print("\n2. Testing Vehicle Detection...")
    test_vehicle_detection()
    
    print("\n3. Testing OCR Engine...")
    test_ocr()
    
    print("\n4. Testing Full Pipeline...")
    test_full_pipeline()
    
    logger.info("=" * 60)
    logger.info("All tests completed!")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()