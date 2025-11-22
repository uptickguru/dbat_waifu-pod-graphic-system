"""
LoRA Training Station with Person Grading Filter
Handles training of LoRA models using high-rated images with human-in-the-loop grading validation.
"""

import os
import json
import torch
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import subprocess
import shutil
from datetime import datetime
import sqlite3
from PIL import Image
import numpy as np

@dataclass
class TrainingImage:
    id: str
    path: str
    rating: float
    person_grade: Optional[float] = None
    technical_score: float = 0.0
    aesthetic_score: float = 0.0
    adult_score: float = 0.0
    content_type: str = "family_safe"
    metadata: Dict = None

class PersonGradingInterface:
    """Simple web interface for human grading of images"""
    
    def __init__(self, port: int = 8080):
        self.port = port
        self.grades = {}
        
    def start_grading_session(self, images: List[TrainingImage]) -> Dict[str, float]:
        """Start a grading session for human validation"""
        logging.info(f"Starting person grading session for {len(images)} images")
        
        # Simple CLI interface for now - can be replaced with web interface
        grades = {}
        for img in images:
            try:
                # Display image info
                print(f"\nImage: {img.path}")
                print(f"AI Rating: {img.rating:.2f}")
                print(f"Technical: {img.technical_score:.2f}, Aesthetic: {img.aesthetic_score:.2f}")
                
                # Get human input
                while True:
                    try:
                        grade = float(input("Enter grade (0-10, or -1 to skip): "))
                        if grade == -1:
                            break
                        if 0 <= grade <= 10:
                            grades[img.id] = grade / 10.0  # Normalize to 0-1
                            break
                        else:
                            print("Please enter a grade between 0 and 10")
                    except ValueError:
                        print("Please enter a valid number")
                        
            except Exception as e:
                logging.error(f"Error grading image {img.id}: {e}")
                
        return grades

class LoRATrainingStation:
    """
    Manages LoRA model training using high-rated images with person grading validation.
    """
    
    def __init__(self, config_path: str = "config/lora_training.json"):
        self.config = self.load_config(config_path)
        self.db_path = self.config.get('db_path', 'data/lora_training.db')
        self.training_dir = Path(self.config.get('training_dir', 'training/lora'))
        self.output_dir = Path(self.config.get('output_dir', 'models/lora'))
        self.person_grader = PersonGradingInterface()
        
        # Setup directories
        self.training_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self.init_database()
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
    def load_config(self, config_path: str) -> Dict:
        """Load training configuration"""
        default_config = {
            'db_path': 'data/lora_training.db',
            'training_dir': 'training/lora',
            'output_dir': 'models/lora',
            'min_rating': 0.8,
            'person_grading_threshold': 0.7,
            'person_grading_sample_size': 50,
            'training_epochs': 10,
            'learning_rate': 1e-4,
            'batch_size': 4,
            'rank': 32,
            'alpha': 16,
            'target_modules': ['to_k', 'to_q', 'to_v', 'to_out.0'],
            'base_model': 'stabilityai/stable-diffusion-xl-base-1.0',
            'validation_split': 0.2,
            'auto_train': True,
            'train_frequency_hours': 24
        }
        
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                default_config.update(config)
        except FileNotFoundError:
            self.logger.info(f"Config file {config_path} not found, using defaults")
            
        return default_config
    
    def init_database(self):
        """Initialize training database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS training_sessions (
                id TEXT PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'pending',
                config_json TEXT,
                training_images_count INTEGER,
                person_graded_count INTEGER,
                final_rating_avg REAL,
                model_path TEXT,
                training_duration REAL,
                error_message TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS training_images (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                image_path TEXT,
                ai_rating REAL,
                person_grade REAL,
                technical_score REAL,
                aesthetic_score REAL,
                adult_score REAL,
                content_type TEXT,
                included_in_training BOOLEAN DEFAULT FALSE,
                FOREIGN KEY (session_id) REFERENCES training_sessions (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS person_grading_results (
                id TEXT PRIMARY KEY,
                session_id TEXT,
                image_id TEXT,
                grade REAL,
                graded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                grader_notes TEXT,
                FOREIGN KEY (session_id) REFERENCES training_sessions (id),
                FOREIGN KEY (image_id) REFERENCES training_images (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def select_training_images(self, limit: int = None) -> List[TrainingImage]:
        """Select high-rated images for training with person grading filter"""
        conn = sqlite3.connect('data/waifu_content.db')  # Main content DB
        cursor = conn.cursor()
        
        # Query high-rated images
        query = '''
            SELECT id, file_path, overall_score, technical_score, aesthetic_score, adult_score, content_type, metadata_json
            FROM images 
            WHERE overall_score >= ? AND content_type = 'family_safe'
            ORDER BY overall_score DESC
        '''
        
        if limit:
            query += f' LIMIT {limit}'
            
        cursor.execute(query, (self.config['min_rating'],))
        rows = cursor.fetchall()
        conn.close()
        
        images = []
        for row in rows:
            img = TrainingImage(
                id=row[0],
                path=row[1],
                rating=row[2],
                technical_score=row[3],
                aesthetic_score=row[4],
                adult_score=row[5],
                content_type=row[6],
                metadata=json.loads(row[7]) if row[7] else {}
            )
            images.append(img)
            
        self.logger.info(f"Selected {len(images)} high-rated images for training consideration")
        return images
    
    def apply_person_grading_filter(self, images: List[TrainingImage]) -> List[TrainingImage]:
        """Apply human grading validation to filter training images"""
        if not self.config.get('person_grading_enabled', True):
            return images
            
        # Sample images for person grading
        sample_size = min(self.config['person_grading_sample_size'], len(images))
        sample_images = images[:sample_size]
        
        self.logger.info(f"Starting person grading for {len(sample_images)} images")
        
        # Get human grades
        person_grades = self.person_grader.start_grading_session(sample_images)
        
        # Update images with person grades
        for img in images:
            if img.id in person_grades:
                img.person_grade = person_grades[img.id]
        
        # Filter based on person grading threshold
        filtered_images = []
        for img in images:
            if img.person_grade is not None:
                if img.person_grade >= self.config['person_grading_threshold']:
                    filtered_images.append(img)
            else:
                # If not person-graded, use AI rating with confidence penalty
                confidence_adjusted_rating = img.rating * 0.9  # 10% penalty
                if confidence_adjusted_rating >= self.config['min_rating']:
                    filtered_images.append(img)
        
        self.logger.info(f"Person grading filter: {len(images)} -> {len(filtered_images)} images")
        return filtered_images
    
    def prepare_training_data(self, images: List[TrainingImage], session_id: str) -> str:
        """Prepare training data directory and metadata"""
        session_dir = self.training_dir / session_id
        session_dir.mkdir(exist_ok=True)
        
        # Copy images to training directory
        image_dir = session_dir / "images"
        image_dir.mkdir(exist_ok=True)
        
        training_metadata = []
        
        for i, img in enumerate(images):
            # Copy image
            dest_path = image_dir / f"{i:04d}.jpg"
            shutil.copy2(img.path, dest_path)
            
            # Create caption file
            caption_path = image_dir / f"{i:04d}.txt"
            caption = self.generate_caption(img)
            caption_path.write_text(caption)
            
            # Training metadata
            training_metadata.append({
                'image_id': img.id,
                'training_path': str(dest_path),
                'caption': caption,
                'rating': img.rating,
                'person_grade': img.person_grade,
                'technical_score': img.technical_score,
                'aesthetic_score': img.aesthetic_score
            })
        
        # Save metadata
        metadata_path = session_dir / "training_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(training_metadata, f, indent=2)
        
        self.logger.info(f"Prepared training data: {len(images)} images in {session_dir}")
        return str(session_dir)
    
    def generate_caption(self, img: TrainingImage) -> str:
        """Generate training caption for image"""
        # Base on content type and metadata
        if img.content_type == 'family_safe':
            if 'anime' in img.metadata.get('tags', []):
                return "anime style, high quality, detailed, beautiful character"
            elif 'fairy' in img.metadata.get('tags', []):
                return "fairy waifu, magical, ethereal, beautiful, detailed"
            elif 'wizard' in img.metadata.get('tags', []):
                return "wizard waifu, magical, mystical, detailed, fantasy"
            else:
                return "beautiful waifu, high quality, detailed, aesthetic"
        else:
            return "beautiful character, high quality, detailed, aesthetic"
    
    def train_lora_model(self, session_id: str, training_dir: str) -> str:
        """Train LoRA model using prepared data"""
        self.logger.info(f"Starting LoRA training for session {session_id}")
        
        output_path = self.output_dir / f"lora_model_{session_id}"
        
        # Training configuration
        training_config = {
            'pretrained_model_name_or_path': self.config['base_model'],
            'train_data_dir': training_dir,
            'output_dir': str(output_path),
            'rank': self.config['rank'],
            'alpha': self.config['alpha'],
            'train_batch_size': self.config['batch_size'],
            'max_train_steps': self.config['training_epochs'] * 100,  # Approximate
            'learning_rate': self.config['learning_rate'],
            'lr_scheduler': 'constant',
            'lr_warmup_steps': 100,
            'target_modules': self.config['target_modules'],
            'resolution': 1024,
            'center_crop': True,
            'random_flip': True,
            'max_grad_norm': 1.0,
            'mixed_precision': 'fp16',
            'gradient_checkpointing': True,
            'use_8bit_adam': True,
            'enable_xformers_memory_efficient_attention': True,
            'seed': 42,
            'validation_prompt': "beautiful waifu, high quality, detailed",
            'num_validation_images': 4,
            'validation_steps': 100,
            'checkpointing_steps': 500,
            'logging_dir': str(output_path / "logs"),
            'report_to': 'tensorboard'
        }
        
        # Save training config
        config_path = Path(training_dir) / "training_config.json"
        with open(config_path, 'w') as f:
            json.dump(training_config, f, indent=2)
        
        # Training command (using diffusers training script)
        cmd = [
            "accelerate", "launch", "--mixed_precision=fp16",
            "train_network.py",  # Kohya SS training script
            f"--pretrained_model_name_or_path={training_config['pretrained_model_name_or_path']}",
            f"--train_data_dir={training_config['train_data_dir']}",
            f"--output_dir={training_config['output_dir']}",
            f"--network_module=networks.lora",
            f"--network_dim={training_config['rank']}",
            f"--network_alpha={training_config['alpha']}",
            f"--resolution={training_config['resolution']}",
            f"--train_batch_size={training_config['train_batch_size']}",
            f"--max_train_steps={training_config['max_train_steps']}",
            f"--learning_rate={training_config['learning_rate']}",
            f"--lr_scheduler={training_config['lr_scheduler']}",
            f"--lr_warmup_steps={training_config['lr_warmup_steps']}",
            f"--max_grad_norm={training_config['max_grad_norm']}",
            f"--mixed_precision={training_config['mixed_precision']}",
            f"--seed={training_config['seed']}",
            "--enable_bucket",
            "--cache_latents",
            "--xformers",
            "--gradient_checkpointing"
        ]
        
        try:
            # Start training
            start_time = datetime.now()
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(Path.cwd()))
            training_duration = (datetime.now() - start_time).total_seconds() / 60  # minutes
            
            if result.returncode == 0:
                self.logger.info(f"LoRA training completed successfully in {training_duration:.1f} minutes")
                
                # Find the trained model
                model_files = list(output_path.glob("*.safetensors"))
                if model_files:
                    model_path = str(model_files[0])
                    self.logger.info(f"Trained model saved to: {model_path}")
                    return model_path
                else:
                    raise Exception("Training completed but no model file found")
            else:
                error_msg = f"Training failed: {result.stderr}"
                self.logger.error(error_msg)
                raise Exception(error_msg)
                
        except Exception as e:
            self.logger.error(f"Training error: {e}")
            raise
    
    def run_training_session(self) -> Dict:
        """Run complete training session with person grading filter"""
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        self.logger.info(f"Starting training session: {session_id}")
        
        # Create session record
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO training_sessions (id, status, config_json) 
            VALUES (?, 'preparing', ?)
        ''', (session_id, json.dumps(self.config)))
        conn.commit()
        
        try:
            # Select training images
            images = self.select_training_images(limit=200)  # Start with 200
            
            if len(images) < 10:
                raise Exception("Not enough high-rated images for training")
            
            # Apply person grading filter
            filtered_images = self.apply_person_grading_filter(images)
            
            if len(filtered_images) < 5:
                raise Exception("Not enough images passed person grading filter")
            
            # Update session with selected images
            cursor.execute('''
                UPDATE training_sessions 
                SET training_images_count = ?, status = 'preparing_data'
                WHERE id = ?
            ''', (len(filtered_images), session_id))
            
            # Save training images to database
            for img in filtered_images:
                cursor.execute('''
                    INSERT INTO training_images (
                        id, session_id, image_path, ai_rating, person_grade,
                        technical_score, aesthetic_score, adult_score, content_type
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    img.id, session_id, img.path, img.rating, img.person_grade,
                    img.technical_score, img.aesthetic_score, img.adult_score, img.content_type
                ))
            
            conn.commit()
            
            # Prepare training data
            training_dir = self.prepare_training_data(filtered_images, session_id)
            
            # Update session status
            cursor.execute('''
                UPDATE training_sessions 
                SET status = 'training', person_graded_count = ?
                WHERE id = ?
            ''', (len([img for img in filtered_images if img.person_grade is not None]), session_id))
            conn.commit()
            
            # Train model
            model_path = self.train_lora_model(session_id, training_dir)
            
            # Calculate final statistics
            avg_rating = sum(img.rating for img in filtered_images) / len(filtered_images)
            
            # Update session completion
            cursor.execute('''
                UPDATE training_sessions 
                SET status = 'completed', 
                    final_rating_avg = ?,
                    model_path = ?,
                    training_duration = ?
                WHERE id = ?
            ''', (avg_rating, model_path, 0, session_id))  # Duration will be updated
            conn.commit()
            
            self.logger.info(f"Training session {session_id} completed successfully")
            
            return {
                'session_id': session_id,
                'status': 'completed',
                'model_path': model_path,
                'training_images': len(filtered_images),
                'person_graded': len([img for img in filtered_images if img.person_grade is not None]),
                'average_rating': avg_rating
            }
            
        except Exception as e:
            error_msg = str(e)
            cursor.execute('''
                UPDATE training_sessions 
                SET status = 'failed', error_message = ?
                WHERE id = ?
            ''', (error_msg, session_id))
            conn.commit()
            
            self.logger.error(f"Training session {session_id} failed: {error_msg}")
            raise
        
        finally:
            conn.close()
    
    def get_training_history(self, limit: int = 10) -> List[Dict]:
        """Get recent training sessions"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, created_at, status, training_images_count, person_graded_count,
                   final_rating_avg, model_path, training_duration, error_message
            FROM training_sessions
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))
        
        sessions = []
        for row in cursor.fetchall():
            sessions.append({
                'session_id': row[0],
                'created_at': row[1],
                'status': row[2],
                'training_images': row[3],
                'person_graded': row[4],
                'average_rating': row[5],
                'model_path': row[6],
                'duration_minutes': row[7],
                'error': row[8]
            })
        
        conn.close()
        return sessions
    
    def auto_train_check(self) -> bool:
        """Check if automatic training should run"""
        if not self.config.get('auto_train', True):
            return False
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check when last training was
        cursor.execute('''
            SELECT MAX(created_at) FROM training_sessions 
            WHERE status = 'completed'
        ''')
        
        last_training = cursor.fetchone()[0]
        conn.close()
        
        if last_training is None:
            return True  # Never trained
            
        # Check if enough time has passed
        last_training_dt = datetime.fromisoformat(last_training)
        hours_since = (datetime.now() - last_training_dt).total_seconds() / 3600
        
        return hours_since >= self.config['train_frequency_hours']

# Example usage and integration
if __name__ == "__main__":
    # Initialize training station
    training_station = LoRATrainingStation()
    
    # Check if auto-training should run
    if training_station.auto_train_check():
        try:
            # Run training session
            result = training_station.run_training_session()
            print(f"Training completed: {result}")
        except Exception as e:
            print(f"Training failed: {e}")
    
    # Get training history
    history = training_station.get_training_history()
    print(f"Recent training sessions: {len(history)}")
    
    # Manual training
    # result = training_station.run_training_session()