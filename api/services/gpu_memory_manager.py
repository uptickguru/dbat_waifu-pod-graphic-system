"""
GPU Memory Management System for Large Image Processing
Handles 4500x4500 and 6000x6000 images efficiently without GPU memory overflow
"""

import asyncio
import gc
import psutil
import torch
import logging
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from PIL import Image
import numpy as np
from pathlib import Path
import time
from concurrent.futures import ThreadPoolExecutor
import threading

logger = logging.getLogger(__name__)

@dataclass
class GPUMemoryConfig:
    """Configuration for GPU memory management"""
    max_batch_size: int = 5  # Process 5 images at a time (conservative)
    max_memory_gb: float = 8.0  # Leave 25% headroom on 12GB GPU
    base_resolution: int = 1024  # Start with smaller base images
    upscale_factor: int = 4  # 1024 -> 4096 (close to 4500)
    target_dpi: int = 300
    memory_monitor_interval: float = 1.0  # Check memory every second
    cleanup_threshold: float = 0.85  # Cleanup when 85% memory used

@dataclass
class ImageProcessingJob:
    """Represents a single image processing job"""
    job_id: str
    campaign_id: str
    provider: str
    product_type: str
    base_image_path: Optional[str] = None
    final_dimensions: Optional[Tuple[int, int]] = None
    status: str = "pending"
    memory_used_mb: float = 0.0
    processing_time: float = 0.0

class GPUMemoryManager:
    """
    Manages GPU memory for processing large images (4500x4500, 6000x6000)
    Uses batch processing and intelligent memory cleanup
    """
    
    def __init__(self, config: GPUMemoryConfig = None):
        self.config = config or GPUMemoryConfig()
        self.active_jobs: Dict[str, ImageProcessingJob] = {}
        self.job_queue: asyncio.Queue = asyncio.Queue()
        self.processing_semaphore = asyncio.Semaphore(self.config.max_batch_size)
        self.memory_monitor_task = None
        self.executor = ThreadPoolExecutor(max_workers=2)
        self._stop_event = asyncio.Event()
        
        # Memory tracking
        self.peak_memory_mb = 0
        self.current_memory_mb = 0
        self.total_processed = 0
        
    async def start(self):
        """Start the memory manager and monitoring"""
        logger.info("Starting GPU Memory Manager")
        self.memory_monitor_task = asyncio.create_task(self._monitor_memory())
        
        # Start worker tasks
        workers = [
            asyncio.create_task(self._process_worker())
            for _ in range(self.config.max_batch_size)
        ]
        
        return workers
        
    async def stop(self):
        """Stop the memory manager"""
        logger.info("Stopping GPU Memory Manager")
        self._stop_event.set()
        
        if self.memory_monitor_task:
            self.memory_monitor_task.cancel()
            
        # Wait for queue to empty
        await self.job_queue.join()
        
        # Cleanup
        self.executor.shutdown(wait=True)
        torch.cuda.empty_cache()
        gc.collect()
        
    def estimate_memory_usage(self, width: int, height: int, channels: int = 4) -> float:
        """
        Estimate memory usage for an image in MB
        Formula: (width * height * channels * bytes_per_channel) / (1024 * 1024)
        Plus 20% overhead for processing
        """
        base_memory = (width * height * channels * 4) / (1024 * 1024)  # 4 bytes per float32
        processing_overhead = base_memory * 0.2  # 20% overhead
        return base_memory + processing_overhead
        
    def get_available_memory(self) -> float:
        """Get available GPU memory in MB"""
        if torch.cuda.is_available():
            return torch.cuda.get_device_properties(0).total_memory / (1024 * 1024)
        return 0
        
    def get_used_memory(self) -> float:
        """Get currently used GPU memory in MB"""
        if torch.cuda.is_available():
            return torch.cuda.memory_allocated() / (1024 * 1024)
        return 0
        
    async def _monitor_memory(self):
        """Monitor GPU memory usage and cleanup when needed"""
        while not self._stop_event.is_set():
            try:
                current_usage = self.get_used_memory()
                available = self.get_available_memory()
                usage_percentage = current_usage / available if available > 0 else 0
                
                self.current_memory_mb = current_usage
                self.peak_memory_mb = max(self.peak_memory_mb, current_usage)
                
                if usage_percentage > self.config.cleanup_threshold:
                    logger.warning(f"GPU memory usage high: {usage_percentage:.1%}")
                    await self._emergency_cleanup()
                    
                await asyncio.sleep(self.config.memory_monitor_interval)
                
            except Exception as e:
                logger.error(f"Memory monitor error: {e}")
                await asyncio.sleep(self.config.memory_monitor_interval)
                
    async def _emergency_cleanup(self):
        """Emergency memory cleanup when usage is high"""
        logger.info("Performing emergency GPU memory cleanup")
        
        # Clear PyTorch cache
        torch.cuda.empty_cache()
        
        # Force garbage collection
        gc.collect()
        
        # Clear any completed jobs from memory
        completed_jobs = [
            job_id for job_id, job in self.active_jobs.items()
            if job.status == "completed"
        ]
        
        for job_id in completed_jobs:
            del self.active_jobs[job_id]
            
        logger.info(f"Emergency cleanup completed. Removed {len(completed_jobs)} jobs")
        
    async def submit_job(self, job: ImageProcessingJob) -> str:
        """Submit an image processing job"""
        await self.job_queue.put(job)
        self.active_jobs[job.job_id] = job
        logger.info(f"Submitted job {job.job_id} for campaign {job.campaign_id}")
        return job.job_id
        
    async def _process_worker(self):
        """Worker task that processes jobs from the queue"""
        while not self._stop_event.is_set():
            try:
                # Get job with timeout
                job = await asyncio.wait_for(self.job_queue.get(), timeout=1.0)
                
                async with self.processing_semaphore:
                    await self._process_job(job)
                    
                self.job_queue.task_done()
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Worker error: {e}")
                
    async def _process_job(self, job: ImageProcessingJob):
        """Process a single image job with memory management"""
        start_time = time.time()
        job.status = "processing"
        
        try:
            logger.info(f"Processing job {job.job_id}")
            
            # Check memory before processing
            memory_before = self.get_used_memory()
            
            # Generate base image at lower resolution
            base_image = await self._generate_base_image(job)
            
            # Upscale to final dimensions
            final_image = await self._upscale_image(base_image, job.final_dimensions)
            
            # Optimize for POD provider
            optimized_image = await self._optimize_for_provider(
                final_image, job.provider, job.product_type
            )
            
            # Save optimized image
            output_path = await self._save_optimized_image(optimized_image, job)
            
            # Update job status
            job.status = "completed"
            job.base_image_path = output_path
            job.memory_used_mb = self.get_used_memory() - memory_before
            job.processing_time = time.time() - start_time
            
            self.total_processed += 1
            
            logger.info(
                f"Completed job {job.job_id} in {job.processing_time:.1f}s, "
                f"memory used: {job.memory_used_mb:.1f}MB"
            )
            
        except Exception as e:
            job.status = "failed"
            job.processing_time = time.time() - start_time
            logger.error(f"Job {job.job_id} failed: {e}")
            
        finally:
            # Always cleanup after processing
            torch.cuda.empty_cache()
            gc.collect()
            
    async def _generate_base_image(self, job: ImageProcessingJob) -> Image.Image:
        """Generate base image at lower resolution"""
        # This would integrate with your existing image generation pipeline
        # For now, create a placeholder
        base_size = self.config.base_resolution
        
        # Simulate image generation (replace with your actual generation logic)
        image = Image.new('RGBA', (base_size, base_size), (255, 0, 0, 255))
        
        # Add some content (this would be your AI-generated content)
        from PIL import ImageDraw, ImageFont
        draw = ImageDraw.Draw(image)
        
        try:
            font = ImageFont.truetype("arial.ttf", 50)
        except:
            font = ImageFont.load_default()
            
        draw.text((50, 50), f"Campaign: {job.campaign_id}", fill=(255, 255, 255), font=font)
        draw.text((50, 120), f"Provider: {job.provider}", fill=(255, 255, 255), font=font)
        
        return image
        
    async def _upscale_image(self, base_image: Image.Image, 
                           target_dimensions: Tuple[int, int]) -> Image.Image:
        """Upscale image to final dimensions using AI upscaling"""
        target_width, target_height = target_dimensions
        
        # Use high-quality upscaling (Lanczos)
        upscaled = base_image.resize((target_width, target_height), Image.LANCZOS)
        
        # In a real implementation, you'd use AI upscaling like ESRGAN or Real-ESRGAN
        # This would require loading the upscaling model, which uses significant GPU memory
        
        return upscaled
        
    async def _optimize_for_provider(self, image: Image.Image, provider: str, 
                                   product_type: str) -> Image.Image:
        """Optimize image for specific POD provider"""
        # This would integrate with your existing POD optimizer
        # For now, just ensure correct DPI and format
        
        # Convert to RGB if needed (remove alpha for most POD providers)
        if image.mode == 'RGBA':
            # Create white background
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[-1])
            image = background
            
        return image
        
    async def _save_optimized_image(self, image: Image.Image, 
                                  job: ImageProcessingJob) -> str:
        """Save optimized image with proper metadata"""
        output_dir = Path("optimized_images") / job.campaign_id
        output_dir.mkdir(parents=True, exist_ok=True)
        
        filename = f"{job.job_id}_{job.provider}_{job.product_type}.png"
        output_path = output_dir / filename
        
        # Save with proper DPI metadata
        image.save(
            output_path,
            'PNG',
            dpi=(self.config.target_dpi, self.config.target_dpi),
            optimize=True
        )
        
        return str(output_path)
        
    def get_stats(self) -> Dict:
        """Get processing statistics"""
        return {
            "total_processed": self.total_processed,
            "active_jobs": len(self.active_jobs),
            "current_memory_mb": self.current_memory_mb,
            "peak_memory_mb": self.peak_memory_mb,
            "queue_size": self.job_queue.qsize(),
            "available_gpu_memory": self.get_available_memory(),
            "used_gpu_memory": self.get_used_memory()
        }

# Usage example and testing
async def test_gpu_memory_manager():
    """Test the GPU memory manager with sample jobs"""
    
    # Create memory manager
    config = GPUMemoryConfig(max_batch_size=3, max_memory_gb=6.0)
    manager = GPUMemoryManager(config)
    
    # Start workers
    workers = await manager.start()
    
    # Create test jobs
    test_jobs = [
        ImageProcessingJob(
            job_id=f"test_job_{i}",
            campaign_id="christmas_campaign",
            provider="printify",
            product_type="tshirt",
            final_dimensions=(4500, 5400)
        )
        for i in range(10)
    ]
    
    # Submit jobs
    logger.info("Submitting test jobs...")
    job_ids = []
    for job in test_jobs:
        job_id = await manager.submit_job(job)
        job_ids.append(job_id)
        
    # Wait for completion
    logger.info("Waiting for jobs to complete...")
    await asyncio.sleep(30)  # Wait for processing
    
    # Get stats
    stats = manager.get_stats()
    logger.info(f"Processing stats: {stats}")
    
    # Stop manager
    await manager.stop()
    
    return stats

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run test
    asyncio.run(test_gpu_memory_manager())