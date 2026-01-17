import cv2
import numpy as np
import easyocr
import re
from typing import Optional, Tuple, List
from loguru import logger
from app.core.config import settings


class OCREngine:
    """
    Handles license plate text recognition using EasyOCR
    Includes preprocessing and validation
    """
    
    def __init__(self, languages: Optional[List[str]] = None, gpu: Optional[bool] = None):
        """
        Initialize OCR engine
        
        Args:
            languages: List of language codes (e.g., ['en', 'hi'])
            gpu: Use GPU acceleration
        """
        self.languages = languages or settings.ocr_languages_list
        self.gpu = gpu if gpu is not None else settings.OCR_GPU
        self.confidence_threshold = settings.OCR_CONFIDENCE_THRESHOLD
        self.reader: Optional[easyocr.Reader] = None
        
        logger.info(f"Initializing OCR Engine - Languages: {self.languages}, GPU: {self.gpu}")
        self._load_reader()
    
    def _load_reader(self):
        """Load EasyOCR reader"""
        try:
            self.reader = easyocr.Reader(
                self.languages,
                gpu=self.gpu,
                verbose=False
            )
            logger.success("EasyOCR reader loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load EasyOCR reader: {e}")
            raise
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for better OCR accuracy
        
        Args:
            image: Input image (BGR format)
        
        Returns:
            np.ndarray: Preprocessed image
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        h, w = gray.shape
        if w < 200:
            scale = 200 / w
            gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        
        denoised = cv2.bilateralFilter(gray, 11, 17, 17)
        
        thresh = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,
            2
        )
        
        # Morphological operations to clean up
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return morph
    
    def detect_plate_region(self, vehicle_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Detect and extract license plate region from vehicle image
        
        Args:
            vehicle_image: Cropped vehicle image
        
        Returns:
            Optional[np.ndarray]: Cropped plate region if found
        """
        try:
            gray = cv2.cvtColor(vehicle_image, cv2.COLOR_BGR2GRAY)
            
            filtered = cv2.bilateralFilter(gray, 11, 17, 17)
            
            edged = cv2.Canny(filtered, 30, 200)
            
            contours, _ = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
            contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]
            
            plate_contour = None
            
            # Look for license plate
            for contour in contours:
                perimeter = cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, 0.018 * perimeter, True)
                
                if len(approx) == 4:
                    x, y, w, h = cv2.boundingRect(approx)
                    
                    aspect_ratio = w / float(h)
                    if 2.0 <= aspect_ratio <= 6.0:
                        plate_contour = approx
                        break
            
            # Extract plate region
            if plate_contour is not None:
                x, y, w, h = cv2.boundingRect(plate_contour)
                plate = vehicle_image[y:y+h, x:x+w]
                return plate
            
            # If no plate found, use bottom portion of vehicle (common plate location)
            h, w = vehicle_image.shape[:2]
            bottom_third = vehicle_image[int(h * 0.6):h, :]
            return bottom_third
            
        except Exception as e:
            logger.warning(f"Error detecting plate region: {e}")
            return vehicle_image
    
    def read_text(self, image: np.ndarray, preprocess: bool = True) -> Tuple[str, float]:
        """
        Read text from image using OCR
        
        Args:
            image: Input image
            preprocess: Apply preprocessing
        
        Returns:
            Tuple[str, float]: (detected_text, confidence)
        """
        if self.reader is None:
            logger.error("OCR reader not initialized")
            return "", 0.0
        
        try:
            if preprocess:
                image = self.preprocess_image(image)
            
            results = self.reader.readtext(image)
            
            if not results:
                return "", 0.0
            
            best_result = max(results, key=lambda x: x[2])
            text = best_result[1]
            confidence = best_result[2]
            
            cleaned_text = self.clean_plate_text(text)
            
            logger.debug(f"OCR Result: '{cleaned_text}' (confidence: {confidence:.2f})")
            
            return cleaned_text, confidence
            
        except Exception as e:
            logger.error(f"Error during OCR: {e}")
            return "", 0.0
    
    def clean_plate_text(self, text: str) -> str:
        """
        Clean and format license plate text
        
        Args:
            text: Raw OCR text
        
        Returns:
            str: Cleaned text
        """
        text = re.sub(r'[^A-Z0-9]', '', text.upper())
        
        # Common OCR corrections
        corrections = {
            'O': '0',  # Letter O to zero
            'I': '1',  # Letter I to one
            'S': '5',  # Sometimes S is confused with 5
            'Z': '2',  # Sometimes Z is confused with 2
        }
        
        # This is a simple heuristic - adjust based on your region's plate format
        result = []
        for char in text:
            result.append(corrections.get(char, char))
        
        return ''.join(result)
    
    def validate_plate(self, plate_text: str, confidence: float) -> bool:
        """
        Validate if detected text is likely a valid license plate
        
        Args:
            plate_text: Detected plate text
            confidence: OCR confidence score
        
        Returns:
            bool: True if valid
        """
        if confidence < self.confidence_threshold:
            return False
        
        if not (6 <= len(plate_text) <= 10):
            return False
        
        has_letter = any(c.isalpha() for c in plate_text)
        has_digit = any(c.isdigit() for c in plate_text)
        
        if not (has_letter and has_digit):
            return False
        
        return True
    
    def recognize_plate(self, vehicle_image: np.ndarray) -> Tuple[str, float, Optional[np.ndarray]]:
        """
        Complete pipeline: detect plate region, preprocess, and read text
        
        Args:
            vehicle_image: Cropped vehicle image
        
        Returns:
            Tuple[str, float, Optional[np.ndarray]]: (plate_text, confidence, plate_image)
        """
        plate_region = self.detect_plate_region(vehicle_image)
        
        if plate_region is None:
            return "", 0.0, None
        
        plate_text, confidence = self.read_text(plate_region, preprocess=True)
        
        if self.validate_plate(plate_text, confidence):
            logger.info(f"Valid plate detected: {plate_text} (confidence: {confidence:.2f})")
            return plate_text, confidence, plate_region
        else:
            logger.debug(f"Invalid plate: {plate_text} (confidence: {confidence:.2f})")
            return "", 0.0, None