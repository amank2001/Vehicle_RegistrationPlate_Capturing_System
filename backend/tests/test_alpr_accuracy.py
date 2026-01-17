"""
ALPR Accuracy Testing Suite
Tests detection accuracy under various conditions
"""

import cv2
import numpy as np
import json
from typing import List, Dict

from app.services.alpr.detector import VehicleDetector
from app.services.alpr.ocr_engine import OCREngine


class TestConditions:
    """Test ALPR under various lighting and conditions"""
    
    @staticmethod
    def simulate_brightness(image: np.ndarray, factor: float) -> np.ndarray:
        """
        Adjust image brightness
        
        Args:
            image: Input image
            factor: Brightness factor (0.5 = darker, 1.5 = brighter)
        """
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        hsv = hsv.astype(np.float32)
        hsv[:, :, 2] = hsv[:, :, 2] * factor
        hsv[:, :, 2] = np.clip(hsv[:, :, 2], 0, 255)
        hsv = hsv.astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    
    @staticmethod
    def add_noise(image: np.ndarray, amount: int = 25) -> np.ndarray:
        """Add gaussian noise to simulate poor camera quality"""
        noise = np.random.normal(0, amount, image.shape).astype(np.uint8)
        return cv2.add(image, noise)
    
    @staticmethod
    def simulate_motion_blur(image: np.ndarray, kernel_size: int = 15) -> np.ndarray:
        """Simulate motion blur from moving vehicle"""
        kernel = np.zeros((kernel_size, kernel_size))
        kernel[int((kernel_size - 1) / 2), :] = np.ones(kernel_size)
        kernel = kernel / kernel_size
        return cv2.filter2D(image, -1, kernel)
    
    @staticmethod
    def simulate_rain(image: np.ndarray, intensity: float = 0.5) -> np.ndarray:
        """Simulate rain drops on camera"""
        output = image.copy()
        num_drops = int(intensity * 1000)
        
        for _ in range(num_drops):
            x = np.random.randint(0, image.shape[1])
            y = np.random.randint(0, image.shape[0])
            length = np.random.randint(10, 30)
            cv2.line(output, (x, y), (x + 2, y + length), (200, 200, 200), 1)
        
        return output
    
    @staticmethod
    def simulate_fog(image: np.ndarray, intensity: float = 0.5) -> np.ndarray:
        """Simulate foggy conditions"""
        fog = np.ones_like(image) * 200
        return cv2.addWeighted(image, 1 - intensity, fog, intensity, 0)


class ALPRTestSuite:
    """Complete test suite for ALPR accuracy"""
    
    def __init__(self):
        self.detector = VehicleDetector()
        self.ocr_engine = OCREngine()
        self.test_results = []
    
    def test_lighting_conditions(self, test_image: np.ndarray, ground_truth: str):
        """
        Test under various lighting conditions
        
        Args:
            test_image: Original test image
            ground_truth: Expected license plate text
        """
        conditions = {
            'normal': 1.0,
            'dark': 0.5,
            'very_dark': 0.3,
            'bright': 1.5,
            'very_bright': 2.0,
        }
        
        results = {}
        
        for name, factor in conditions.items():
            # Adjust brightness
            adjusted = TestConditions.simulate_brightness(test_image, factor)
            
            # Run detection
            detected_text, confidence, _ = self.ocr_engine.recognize_plate(adjusted)
            
            # Check accuracy
            is_correct = detected_text == ground_truth
            
            results[name] = {
                'detected': detected_text,
                'confidence': confidence,
                'correct': is_correct,
                'brightness_factor': factor
            }
            
            print(f"Lighting {name}: {detected_text} (conf: {confidence:.2f}) - {'✓' if is_correct else '✗'}")
        
        return results
    
    def test_noise_levels(self, test_image: np.ndarray, ground_truth: str):
        """Test with various noise levels"""
        noise_levels = [0, 10, 25, 50, 75]
        
        results = {}
        
        for noise in noise_levels:
            noisy = TestConditions.add_noise(test_image, noise)
            detected_text, confidence, _ = self.ocr_engine.recognize_plate(noisy)
            
            is_correct = detected_text == ground_truth
            
            results[f'noise_{noise}'] = {
                'detected': detected_text,
                'confidence': confidence,
                'correct': is_correct,
                'noise_level': noise
            }
            
            print(f"Noise {noise}: {detected_text} (conf: {confidence:.2f}) - {'✓' if is_correct else '✗'}")
        
        return results
    
    def test_weather_conditions(self, test_image: np.ndarray, ground_truth: str):
        """Test under simulated weather conditions"""
        conditions = {
            'clear': lambda img: img,
            'light_rain': lambda img: TestConditions.simulate_rain(img, 0.3),
            'heavy_rain': lambda img: TestConditions.simulate_rain(img, 0.7),
            'light_fog': lambda img: TestConditions.simulate_fog(img, 0.3),
            'heavy_fog': lambda img: TestConditions.simulate_fog(img, 0.6),
        }
        
        results = {}
        
        for name, transform in conditions.items():
            transformed = transform(test_image)
            detected_text, confidence, _ = self.ocr_engine.recognize_plate(transformed)
            
            is_correct = detected_text == ground_truth
            
            results[name] = {
                'detected': detected_text,
                'confidence': confidence,
                'correct': is_correct
            }
            
            print(f"Weather {name}: {detected_text} (conf: {confidence:.2f}) - {'✓' if is_correct else '✗'}")
        
        return results
    
    def test_motion_blur(self, test_image: np.ndarray, ground_truth: str):
        """Test with motion blur"""
        blur_levels = [0, 5, 10, 15, 20]
        
        results = {}
        
        for blur in blur_levels:
            if blur == 0:
                blurred = test_image
            else:
                blurred = TestConditions.simulate_motion_blur(test_image, blur)
            
            detected_text, confidence, _ = self.ocr_engine.recognize_plate(blurred)
            
            is_correct = detected_text == ground_truth
            
            results[f'blur_{blur}'] = {
                'detected': detected_text,
                'confidence': confidence,
                'correct': is_correct,
                'blur_kernel': blur
            }
            
            print(f"Blur {blur}: {detected_text} (conf: {confidence:.2f}) - {'✓' if is_correct else '✗'}")
        
        return results
    
    def run_comprehensive_test(
        self,
        test_images: List[tuple],  # [(image, ground_truth), ...]
        output_path: str = './test_results.json'
    ):
        """
        Run comprehensive test suite
        
        Args:
            test_images: List of (image, ground_truth) tuples
            output_path: Path to save results
        """
        print("=" * 60)
        print("ALPR Comprehensive Accuracy Test")
        print("=" * 60)
        
        all_results = []
        
        for idx, (image, ground_truth) in enumerate(test_images):
            print(f"\nTest Image {idx + 1}: Expected '{ground_truth}'")
            print("-" * 60)
            
            test_result = {
                'image_id': idx + 1,
                'ground_truth': ground_truth,
                'lighting': self.test_lighting_conditions(image, ground_truth),
                'noise': self.test_noise_levels(image, ground_truth),
                'weather': self.test_weather_conditions(image, ground_truth),
                'motion': self.test_motion_blur(image, ground_truth)
            }
            
            all_results.append(test_result)
        
        # Calculate overall accuracy
        self._calculate_accuracy(all_results)
        
        # Save results
        with open(output_path, 'w') as f:
            json.dump(all_results, f, indent=2)
        
        print(f"\nResults saved to: {output_path}")
        
        return all_results
    
    def _calculate_accuracy(self, results: List[Dict]):
        """Calculate and display accuracy statistics"""
        print("\n" + "=" * 60)
        print("ACCURACY SUMMARY")
        print("=" * 60)
        
        for category in ['lighting', 'noise', 'weather', 'motion']:
            total = 0
            correct = 0
            
            for result in results:
                for condition, data in result[category].items():
                    total += 1
                    if data['correct']:
                        correct += 1
            
            accuracy = (correct / total * 100) if total > 0 else 0
            print(f"{category.capitalize()} Conditions: {correct}/{total} ({accuracy:.1f}%)")
        
        # Overall
        total_tests = sum(
            len(result['lighting']) + len(result['noise']) + 
            len(result['weather']) + len(result['motion'])
            for result in results
        )
        total_correct = sum(
            sum(1 for data in result['lighting'].values() if data['correct']) +
            sum(1 for data in result['noise'].values() if data['correct']) +
            sum(1 for data in result['weather'].values() if data['correct']) +
            sum(1 for data in result['motion'].values() if data['correct'])
            for result in results
        )
        
        overall = (total_correct / total_tests * 100) if total_tests > 0 else 0
        print(f"\nOVERALL ACCURACY: {total_correct}/{total_tests} ({overall:.1f}%)")


# Example usage
if __name__ == "__main__":
    # Load test images
    # test_images = [
    #     (cv2.imread('test1.jpg'), 'ABC123'),
    #     (cv2.imread('test2.jpg'), 'XYZ789'),
    # ]
    
    # suite = ALPRTestSuite()
    # suite.run_comprehensive_test(test_images)
    
    print("ALPR Test Suite Ready")
    print("Load test images and run: suite.run_comprehensive_test(test_images)")