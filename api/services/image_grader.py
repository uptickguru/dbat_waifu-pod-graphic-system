import asyncio
import cv2
import numpy as np
import torch
import logging
from PIL import Image, ImageStat
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import json
import os
import requests
from io import BytesIO

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ImageGradingResult:
    """Comprehensive grading results for an image"""
    image_id: str
    quality_score: float  # 0-100
    adult_content_score: float  # 0-1 (your 0.03 threshold)
    distortion_score: float  # 0-100 (lower is better)
    attraction_score: float  # 0-100
    overall_score: float  # 0-100
    content_rating: str  # 'safe', 'suggestive', 'adult'
    has_distortion: bool
    is_nft_quality: bool
    is_stock_quality: bool
    grading_metadata: Dict[str, any]
    timestamp: datetime

class TechnicalQualityScorer:
    """Scores technical aspects of image quality"""
    
    def __init__(self):
        self.min_resolution = 512
        self.sharpness_threshold = 50.0
        self.noise_threshold = 30.0
        self.contrast_threshold = 0.3
        
    def calculate_sharpness(self, image: np.ndarray) -> float:
        """Calculate image sharpness using Laplacian variance"""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        variance = laplacian.var()
        
        # Normalize to 0-100 scale
        sharpness_score = min(variance / 1000 * 100, 100)
        return sharpness_score
    
    def calculate_noise_level(self, image: np.ndarray) -> float:
        """Calculate noise level in image"""
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Use fastNlMeansDenoising to estimate noise
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        
        # Calculate difference (noise estimate)
        noise = cv2.absdiff(gray, denoised)
        noise_score = np.mean(noise)
        
        # Normalize to 0-100 (lower noise = higher score)
        noise_score = max(0, 100 - (noise_score / 255 * 100))
        return noise_score
    
    def calculate_contrast(self, image: np.ndarray) -> float:
        """Calculate image contrast"""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Calculate standard deviation as contrast measure
        contrast = gray.std()
        
        # Normalize to 0-100
        contrast_score = min(contrast / 64 * 100, 100)
        return contrast_score
    
    def check_resolution(self, image: np.ndarray) -> float:
        """Check if resolution meets minimum requirements"""
        height, width = image.shape[:2]
        
        if width < self.min_resolution or height < self.min_resolution:
            return 0.0
        
        # Bonus points for higher resolution (up to 1024x1024)
        resolution_score = min((width * height) / (1024 * 1024) * 100, 100)
        return resolution_score
    
    def detect_artifacts(self, image: np.ndarray) -> float:
        """Detect compression artifacts and other distortions"""
        # Convert to YUV color space for better artifact detection
        yuv = cv2.cvtColor(image, cv2.COLOR_RGB2YUV)
        y_channel = yuv[:,:,0]
        
        # Detect blockiness (common compression artifact)
        blockiness_score = self._detect_blockiness(y_channel)
        
        # Detect ringing artifacts
        ringing_score = self._detect_ringing(y_channel)
        
        # Combine scores (lower artifact = higher score)
        artifact_score = (blockiness_score + ringing_score) / 2
        return artifact_score
    
    def _detect_blockiness(self, gray_image: np.ndarray) -> float:
        """Detect blockiness artifacts"""
        # Simple blockiness detection using edge detection
        edges = cv2.Canny(gray_image, 50, 150)
        
        # Look for regular patterns (8x8 blocks typical in JPEG)
        blockiness = 0
        height, width = edges.shape
        
        for y in range(0, height - 8, 8):
            for x in range(0, width - 8, 8):
                block = edges[y:y+8, x:x+8]
                if np.sum(block) > 0:
                    blockiness += 1
        
        # Normalize to 0-100 (lower blockiness = higher score)
        max_blocks = (height // 8) * (width // 8)
        blockiness_score = max(0, 100 - (blockiness / max_blocks * 100))
        return blockiness_score
    
    def _detect_ringing(self, gray_image: np.ndarray) -> float:
        """Detect ringing artifacts around edges"""
        # Apply Laplacian to detect overshoot
        laplacian = cv2.Laplacian(gray_image, cv2.CV_64F)
        
        # Count pixels with extreme values (ringing)
        ringing_pixels = np.sum(np.abs(laplacian) > 100)
        total_pixels = gray_image.size
        
        # Normalize to 0-100 (less ringing = higher score)
        ringing_score = max(0, 100 - (ringing_pixels / total_pixels * 100))
        return ringing_score
    
    def score_image(self, image: np.ndarray) -> Dict[str, float]:
        """Calculate comprehensive technical quality score"""
        scores = {
            'sharpness': self.calculate_sharpness(image),
            'noise_level': self.calculate_noise_level(image),
            'contrast': self.calculate_contrast(image),
            'resolution': self.check_resolution(image),
            'artifacts': self.detect_artifacts(image)
        }
        
        # Weighted average for overall technical score
        weights = {
            'sharpness': 0.3,
            'noise_level': 0.25,
            'contrast': 0.15,
            'resolution': 0.15,
            'artifacts': 0.15
        }
        
        overall_score = sum(scores[key] * weights[key] for key in weights)
        scores['overall'] = overall_score
        
        return scores

class AdultContentDetector:
    """Detects adult content with your 0.03 threshold"""
    
    def __init__(self, threshold: float = 0.03):
        self.threshold = threshold
        
        # Try to load NudeNet model (lightweight adult content detection)
        try:
            from nudenet import NudeDetector
            self.detector = NudeDetector()
            self.model_available = True
            logger.info("NudeNet detector loaded successfully")
        except ImportError:
            logger.warning("NudeNet not available, using fallback detection")
            self.model_available = False
            self.detector = None
    
    def detect_skin_tones(self, image: np.ndarray) -> float:
        """Fallback skin tone detection if NudeNet unavailable"""
        # Convert to HSV for better skin detection
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        
        # Define skin tone range in HSV
        lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        
        # Create skin mask
        skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)
        
        # Calculate skin percentage
        skin_pixels = np.sum(skin_mask > 0)
        total_pixels = image.shape[0] * image.shape[1]
        skin_percentage = skin_pixels / total_pixels
        
        # Convert to adult content score (0-1 scale)
        # Higher skin percentage = higher adult content score
        adult_score = min(skin_percentage * 2, 1.0)  # Cap at 1.0
        
        return adult_score
    
    def detect_suggestive_poses(self, image: np.ndarray) -> float:
        """Basic suggestive pose detection using body proportions"""
        # This is a simplified version - in production you'd use pose estimation
        
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Detect edges
        edges = cv2.Canny(gray, 50, 150)
        
        # Find contours
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        suggestive_score = 0.0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 1000:  # Only consider large contours
                x, y, w, h = cv2.boundingRect(contour)
                
                # Check for suggestive aspect ratios
                aspect_ratio = w / h if h > 0 else 0
                
                # Tall/narrow regions might be suggestive
                if aspect_ratio < 0.5 and h > w * 2:
                    suggestive_score += 0.1
        
        return min(suggestive_score, 1.0)
    
    def score_adult_content(self, image: np.ndarray) -> Dict[str, float]:
        """Score adult content with your 0.03 threshold"""
        
        if self.model_available and self.detector:
            try:
                # Use NudeNet for accurate detection
                detections = self.detector.detect(image)
                
                # Calculate overall adult content score
                adult_score = 0.0
                exposed_score = 0.0
                
                for detection in detections:
                    if detection['class'] in ['EXPOSED_BREAST_F', 'EXPOSED_GENITALIA_F', 'EXPOSED_BUTTOCKS']:
                        exposed_score = max(exposed_score, detection['score'])
                    elif 'EXPOSED' in detection['class']:
                        adult_score = max(adult_score, detection['score'])
                
                # Combine scores
                total_score = max(adult_score, exposed_score)
                
                return {
                    'adult_content_score': total_score,
                    'exposed_score': exposed_score,
                    'detections': detections,
                    'threshold_exceeded': total_score > self.threshold,
                    'method': 'nudenet'
                }
                
            except Exception as e:
                logger.error(f"NudeNet detection failed: {e}")
                # Fall back to basic detection
        
        # Fallback detection
        skin_score = self.detect_skin_tones(image)
        pose_score = self.detect_suggestive_poses(image)
        
        # Combine scores
        combined_score = max(skin_score, pose_score)
        
        return {
            'adult_content_score': combined_score,
            'skin_tone_score': skin_score,
            'pose_score': pose_score,
            'threshold_exceeded': combined_score > self.threshold,
            'method': 'fallback'
        }

class AestheticScorer:
    """Scores aesthetic appeal of images"""
    
    def __init__(self):
        # Color harmony weights
        self.color_weights = {
            'complementary': 0.3,
            'analogous': 0.2,
            'triadic': 0.2,
            'monochromatic': 0.1,
            'contrast': 0.2
        }
    
    def analyze_color_harmony(self, image: np.ndarray) -> float:
        """Analyze color harmony and appeal"""
        # Convert to LAB color space for better color analysis
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        
        # Calculate color histogram
        hist_r = cv2.calcHist([image[:,:,0]], [0], None, [256], [0, 256])
        hist_g = cv2.calcHist([image[:,:,1]], [0], None, [256], [0, 256])
        hist_b = cv2.calcHist([image[:,:,2]], [0], None, [256], [0, 256])
        
        # Calculate color diversity (entropy)
        color_entropy = 0
        for hist in [hist_r, hist_g, hist_b]:
            hist_norm = hist.ravel() / hist.sum()
            hist_norm = hist_norm[hist_norm > 0]
            color_entropy += -np.sum(hist_norm * np.log2(hist_norm))
        
        # Normalize entropy score (0-100)
        color_score = min(color_entropy / 3 * 10, 100)
        return color_score
    
    def analyze_composition(self, image: np.ndarray) -> float:
        """Analyze compositional elements"""
        # Rule of thirds scoring
        height, width = image.shape[:2]
        
        # Calculate rule of thirds intersections
        third_w = width // 3
        third_h = height // 3
        
        # Convert to grayscale for edge detection
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        
        # Detect edges (important compositional elements)
        edges = cv2.Canny(gray, 50, 150)
        
        # Check edge density at rule of thirds intersections
        intersection_score = 0
        for y in [third_h, 2 * third_h]:
            for x in [third_w, 2 * third_w]:
                # Sample 50x50 region around intersection
                x_start = max(0, x - 25)
                y_start = max(0, y - 25)
                x_end = min(width, x + 25)
                y_end = min(height, y + 25)
                
                region = edges[y_start:y_end, x_start:x_end]
                intersection_score += np.sum(region) / region.size
        
        # Normalize to 0-100
        composition_score = min(intersection_score / 255 * 100, 100)
        return composition_score
    
    def analyze_facial_features(self, image: np.ndarray) -> float:
        """Detect and score facial attractiveness"""
        try:
            # Try to use OpenCV face detection
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            if len(faces) > 0:
                # Simple facial symmetry scoring
                face_score = 0
                for (x, y, w, h) in faces:
                    face_region = gray[y:y+h, x:x+w]
                    
                    # Calculate facial symmetry
                    left_half = face_region[:, :w//2]
                    right_half = cv2.flip(face_region[:, w//2:], 1)
                    
                    # Resize to same dimensions
                    min_height = min(left_half.shape[0], right_half.shape[0])
                    left_half = left_half[:min_height, :]
                    right_half = right_half[:min_height, :]
                    
                    # Calculate symmetry score
                    if left_half.size > 0 and right_half.size > 0:
                        symmetry = cv2.matchTemplate(left_half, right_half, cv2.TM_CCOEFF_NORMED)[0][0]
                        face_score += symmetry * 100
                
                return min(face_score / len(faces), 100)
            
        except Exception as e:
            logger.error(f"Facial feature analysis failed: {e}")
        
        return 50.0  # Neutral score if no faces detected
    
    def score_aesthetics(self, image: np.ndarray) -> Dict[str, float]:
        """Score aesthetic appeal"""
        color_score = self.analyze_color_harmony(image)
        composition_score = self.analyze_composition(image)
        facial_score = self.analyze_facial_features(image)
        
        # Weighted average
        weights = {'color': 0.4, 'composition': 0.35, 'facial': 0.25}
        overall_score = (
            color_score * weights['color'] +
            composition_score * weights['composition'] +
            facial_score * weights['facial']
        )
        
        return {
            'attraction_score': overall_score,
            'color_harmony': color_score,
            'composition': composition_score,
            'facial_features': facial_score
        }

class DistortionDetector:
    """Detects various types of image distortions"""
    
    def __init__(self):
        self.blur_threshold = 100.0
        self.blockiness_threshold = 20.0
        self.noise_threshold = 30.0
    
    def detect_blur(self, image: np.ndarray) -> float:
        """Detect blur using Laplacian variance"""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Convert to distortion score (higher blur = higher distortion)
        blur_score = max(0, 100 - (variance / self.blur_threshold * 100))
        return blur_score
    
    def detect_compression_artifacts(self, image: np.ndarray) -> float:
        """Detect JPEG compression artifacts"""
        # Convert to YUV for better artifact detection
        yuv = cv2.cvtColor(image, cv2.COLOR_RGB2YUV)
        y_channel = yuv[:,:,0]
        
        # Look for blocking patterns (8x8 JPEG blocks)
        height, width = y_channel.shape
        blockiness = 0.0
        
        # Check horizontal blocking
        for y in range(8, height - 8, 8):
            row_diff = np.abs(y_channel[y, :] - y_channel[y-1, :])
            blockiness += np.mean(row_diff)
        
        # Check vertical blocking
        for x in range(8, width - 8, 8):
            col_diff = np.abs(y_channel[:, x] - y_channel[:, x-1])
            blockiness += np.mean(col_diff)
        
        # Normalize to distortion score
        avg_blockiness = blockiness / ((height // 8) + (width // 8))
        compression_score = min(avg_blockiness / self.blockiness_threshold * 100, 100)
        
        return compression_score
    
    def detect_noise(self, image: np.ndarray) -> float:
        """Detect image noise"""
        # Use fast non-local means denoising
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        
        # Calculate noise as difference
        noise = cv2.absdiff(gray, denoised)
        noise_level = np.std(noise)
        
        # Convert to distortion score
        noise_score = min(noise_level / self.noise_threshold * 100, 100)
        return noise_score
    
    def detect_geometric_distortion(self, image: np.ndarray) -> float:
        """Detect geometric distortions (warping, stretching)"""
        # Look for unnatural aspect ratios or perspective issues
        height, width = image.shape[:2]
        aspect_ratio = width / height
        
        # Normal aspect ratios for portraits/photos
        if 0.5 <= aspect_ratio <= 2.0:
            geometric_score = 0.0
        else:
            # Penalize extreme aspect ratios
            geometric_score = min(abs(aspect_ratio - 1.0) * 50, 100)
        
        return geometric_score
    
    def score_distortion(self, image: np.ndarray) -> Dict[str, float]:
        """Score various types of distortion"""
        blur_score = self.detect_blur(image)
        compression_score = self.detect_compression_artifacts(image)
        noise_score = self.detect_noise(image)
        geometric_score = self.detect_geometric_distortion(image)
        
        # Overall distortion score (lower is better)
        overall_score = max(blur_score, compression_score, noise_score, geometric_score)
        
        return {
            'distortion_score': overall_score,
            'blur': blur_score,
            'compression': compression_score,
            'noise': noise_score,
            'geometric': geometric_score
        }

class LearningGrader:
    """Main image grading system that learns from your preferences"""
    
    def __init__(self, adult_threshold: float = 0.03):
        self.adult_threshold = adult_threshold
        
        # Initialize all scoring components
        self.technical_scorer = TechnicalQualityScorer()
        self.adult_detector = AdultContentDetector(threshold)
        self.aesthetic_scorer = AestheticScorer()
        self.distortion_detector = DistortionDetector()
        
        # Learning database (would be persistent in production)
        self.feedback_data = []
        self.learning_weights = {
            'technical': 0.3,
            'adult_content': 0.2,
            'aesthetics': 0.3,
            'distortion': 0.2
        }
    
    def determine_content_rating(self, adult_score: float, channel_type: str) -> str:
        """Determine content rating based on adult content score and channel"""
        
        if channel_type in ['family', 'clean', 'anime']:
            # Strict for family channels
            if adult_score > 0.03:  # Your threshold
                return 'adult'
            elif adult_score > 0.01:
                return 'suggestive'
            else:
                return 'safe'
        
        elif channel_type in ['suggestive', 'mature']:
            # More permissive for adult channels
            if adult_score > 0.8:
                return 'adult'
            elif adult_score > 0.03:
                return 'suggestive'
            else:
                return 'safe'
        
        else:
            # Default to safe
            return 'safe' if adult_score <= 0.03 else 'adult'
    
    def calculate_overall_score(self, scores: Dict[str, any], channel_type: str) -> float:
        """Calculate overall score with learning weights"""
        
        # Base scores
        technical_score = scores['technical']['overall']
        adult_score = scores['adult_content']['adult_content_score']
        aesthetic_score = scores['aesthetics']['attraction_score']
        distortion_score = scores['distortion']['distortion_score']
        
        # Adjust for channel type
        if channel_type == 'family':
            # Penalize adult content heavily for family channels
            adult_penalty = adult_score * 50  # Heavy penalty
            adjusted_score = technical_score + aesthetic_score - distortion_score - adult_penalty
        else:
            # Adult channels - focus on technical quality and aesthetics
            adjusted_score = technical_score + aesthetic_score - (distortion_score * 0.5)
        
        # Normalize to 0-100
        final_score = max(0, min(adjusted_score, 100))
        return final_score
    
    def grade_image(self, image_path: str, image_id: str, channel_type: str) -> ImageGradingResult:
        """Grade a single image comprehensively"""
        
        logger.info(f"Grading image {image_id} for channel {channel_type}")
        
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Could not load image: {image_path}")
            
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Run all scoring components
            technical_scores = self.technical_scorer.score_image(image)
            adult_scores = self.adult_detector.score_adult_content(image)
            aesthetic_scores = self.aesthetic_scorer.score_aesthetics(image)
            distortion_scores = self.distortion_detector.score_distortion(image)
            
            # Combine all scores
            all_scores = {
                'technical': technical_scores,
                'adult_content': adult_scores,
                'aesthetics': aesthetic_scores,
                'distortion': distortion_scores
            }
            
            # Calculate overall score
            overall_score = self.calculate_overall_score(all_scores, channel_type)
            
            # Determine content rating
            content_rating = self.determine_content_rating(
                adult_scores['adult_content_score'], 
                channel_type
            )
            
            # Determine quality flags
            has_distortion = distortion_scores['distortion_score'] > 25
            is_nft_quality = overall_score > 85 and not has_distortion
            is_stock_quality = overall_score > 80 and content_rating == 'safe'
            
            # Create result
            result = ImageGradingResult(
                image_id=image_id,
                quality_score=technical_scores['overall'],
                adult_content_score=adult_scores['adult_content_score'],
                distortion_score=distortion_scores['distortion_score'],
                attraction_score=aesthetic_scores['attraction_score'],
                overall_score=overall_score,
                content_rating=content_rating,
                has_distortion=has_distortion,
                is_nft_quality=is_nft_quality,
                is_stock_quality=is_stock_quality,
                grading_metadata=all_scores,
                timestamp=datetime.now()
            )
            
            logger.info(f"Image {image_id} graded: overall={overall_score:.1f}, "
                       f"adult={adult_scores['adult_content_score']:.3f}, "
                       f"rating={content_rating}, threshold_exceeded={adult_scores['threshold_exceeded']}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error grading image {image_id}: {e}")
            # Return failed grading result
            return ImageGradingResult(
                image_id=image_id,
                quality_score=0.0,
                adult_content_score=1.0,  # Assume adult if grading fails
                distortion_score=100.0,
                attraction_score=0.0,
                overall_score=0.0,
                content_rating='adult',  # Conservative default
                has_distortion=True,
                is_nft_quality=False,
                is_stock_quality=False,
                grading_metadata={'error': str(e)},
                timestamp=datetime.now()
            )
    
    def add_feedback(self, image_id: str, user_rating: float, notes: str = ""):
        """Add user feedback to improve grading"""
        feedback = {
            'image_id': image_id,
            'user_rating': user_rating,
            'notes': notes,
            'timestamp': datetime.now().isoformat()
        }
        
        self.feedback_data.append(feedback)
        logger.info(f"Added feedback for image {image_id}: {user_rating}/5")
        
        # Update learning weights based on feedback (simplified)
        if len(self.feedback_data) > 10:
            self._update_learning_weights()
    
    def _update_learning_weights(self):
        """Update scoring weights based on user feedback"""
        # This is a simplified learning algorithm
        # In production, you'd use more sophisticated ML
        
        # Analyze feedback patterns and adjust weights
        high_rated = [f for f in self.feedback_data if f['user_rating'] >= 4]
        low_rated = [f for f in self.feedback_data if f['user_rating'] <= 2]
        
        if len(high_rated) > 5 and len(low_rated) > 5:
            # Adjust weights based on what correlates with high ratings
            # This is a simplified example
            if len(high_rated) > len(low_rated) * 2:
                # Users prefer certain characteristics - adjust weights
                self.learning_weights['aesthetics'] = min(0.5, self.learning_weights['aesthetics'] + 0.05)
                logger.info("Updated learning weights based on user feedback")

class BatchImageGrader:
    """Grades batches of images efficiently"""
    
    def __init__(self, adult_threshold: float = 0.03):
        self.grader = LearningGrader(adult_threshold)
        self.batch_size = 10  # Process in batches for efficiency
    
    async def grade_batch(self, image_paths: List[str], channel_type: str) -> List[ImageGradingResult]:
        """Grade a batch of images"""
        results = []
        
        logger.info(f"Grading batch of {len(image_paths)} images for channel {channel_type}")
        
        for i, image_path in enumerate(image_paths):
            image_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{i}"
            
            try:
                result = self.grader.grade_image(image_path, image_id, channel_type)
                results.append(result)
                
                # Small delay to prevent overwhelming the system
                if i % 5 == 0:
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"Failed to grade image {image_path}: {e}")
                continue
        
        logger.info(f"Batch grading complete: {len(results)} images processed")
        return results
    
    def get_batch_summary(self, results: List[ImageGradingResult]) -> Dict[str, any]:
        """Get summary statistics for a batch"""
        if not results:
            return {}
        
        total_images = len(results)
        
        # Content rating distribution
        content_ratings = {}
        for result in results:
            content_ratings[result.content_rating] = content_ratings.get(result.content_rating, 0) + 1
        
        # Quality statistics
        overall_scores = [result.overall_score for result in results]
        quality_scores = [result.quality_score for result in results]
        
        summary = {
            'total_images': total_images,
            'content_ratings': content_ratings,
            'average_overall_score': sum(overall_scores) / total_images,
            'average_quality_score': sum(quality_scores) / total_images,
            'nft_quality_images': sum(1 for r in results if r.is_nft_quality),
            'stock_quality_images': sum(1 for r in results if r.is_stock_quality),
            'images_with_distortion': sum(1 for r in results if r.has_distortion),
            'adult_content_detected': sum(1 for r in results if r.content_rating == 'adult')
        }
        
        return summary

# Usage example
if __name__ == "__main__":
    import asyncio
    
    async def test_grader():
        # Create grader with your 0.03 threshold
        grader = LearningGrader(adult_threshold=0.03)
        
        # Test with a sample image (you'd replace with real path)
        test_image_path = "/path/to/test/image.jpg"
        
        if os.path.exists(test_image_path):
            result = grader.grade_image(test_image_path, "test_001", "family")
            
            print(f"Image grading result:")
            print(f"  Overall Score: {result.overall_score:.1f}/100")
            print(f"  Adult Content Score: {result.adult_content_score:.3f}")
            print(f"  Content Rating: {result.content_rating}")
            print(f"  Threshold Exceeded: {result.adult_content_score > 0.03}")
            print(f"  NFT Quality: {result.is_nft_quality}")
            print(f"  Stock Quality: {result.is_stock_quality}")
        else:
            print("Test image not found - update the path to test")
    
    asyncio.run(test_grader())