"""
CPU-Optimized Memory Management System for POD Processing
Adapted for systems without GPU but running SD models
"""

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import psutil
import json
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class CPUMemoryConfig:
    """Configuration for CPU-based memory management"""
    max_batch_size: int = 2  # Conservative for CPU processing
    max_memory_gb: float = 4.0  # Leave headroom on 8GB system
    base_resolution: int = 512  # Start smaller for CPU
    target_dpi: int = 300
    memory_monitor_interval: float = 2.0
    cleanup_threshold: float = 0.80  # Cleanup at 80% RAM usage
    use_progressive_generation: bool = True
    cpu_cores: int = 4  # Number of CPU cores to use

@dataclass
class CPUProcessingJob:
    """Represents a CPU-based image processing job"""
    job_id: str
    campaign_id: str
    provider: str
    product_type: str
    prompt: str
    final_dimensions: Tuple[int, int]
    
    # Processing state
    base_image_path: Optional[str] = None
    upscaled_image_path: Optional[str] = None
    final_image_path: Optional[str] = None
    
    # Performance tracking
    generation_time: float = 0.0
    upscaling_time: float = 0.0
    total_time: float = 0.0
    memory_peak_mb: float = 0.0
    
    status: str = "pending"

class CPUMemoryManager:
    """
    Memory management for CPU-based image processing
    Optimized for systems running SD models on CPU
    """
    
    def __init__(self, config: CPUMemoryConfig = None):
        self.config = config or CPUMemoryConfig()
        self.active_jobs: Dict[str, CPUProcessingJob] = {}
        self.job_queue: asyncio.Queue = asyncio.Queue()
        self.processing_semaphore = asyncio.Semaphore(self.config.max_batch_size)
        
        # Memory tracking
        self.peak_memory_mb = 0
        self.current_memory_mb = 0
        self.total_processed = 0
        
        # CPU optimization
        self.cpu_usage_history = []
        
    def get_system_memory_info(self) -> Dict[str, float]:
        """Get current system memory usage"""
        memory = psutil.virtual_memory()
        return {
            "total_gb": memory.total / (1024**3),
            "available_gb": memory.available / (1024**3),
            "used_gb": memory.used / (1024**3),
            "percentage": memory.percent
        }
        
    def get_cpu_usage(self) -> float:
        """Get current CPU usage percentage"""
        return psutil.cpu_percent(interval=1)
        
    def estimate_cpu_memory_usage(self, width: int, height: int, channels: int = 4) -> float:
        """Estimate memory usage for CPU processing"""
        # CPU processing typically uses less memory than GPU
        base_memory = (width * height * channels * 4) / (1024 * 1024)
        processing_overhead = base_memory * 0.15  # Lower overhead for CPU
        model_memory = 800  # SD model on CPU uses ~800MB vs 2000MB on GPU
        return base_memory + processing_overhead + model_memory
        
    async def submit_job(self, job: CPUProcessingJob) -> str:
        """Submit a CPU processing job"""
        await self.job_queue.put(job)
        self.active_jobs[job.job_id] = job
        logger.info(f"Submitted CPU job {job.job_id} for campaign {job.campaign_id}")
        return job.job_id
        
    async def process_job_batch(self, jobs: List[CPUProcessingJob]) -> List[Dict]:
        """Process a batch of CPU jobs"""
        results = []
        
        for job in jobs:
            try:
                result = await self._process_single_job(job)
                results.append(result)
            except Exception as e:
                logger.error(f"Job {job.job_id} failed: {e}")
                job.status = "failed"
                results.append({"job_id": job.job_id, "success": False, "error": str(e)})
                
        return results
        
    async def _process_single_job(self, job: CPUProcessingJob) -> Dict:
        """Process a single CPU job with memory management"""
        start_time = time.time()
        job.status = "processing"
        
        try:
            logger.info(f"Processing CPU job {job.job_id}")
            
            # Check memory before processing
            memory_before = self.get_system_memory_info()
            
            # Step 1: Generate base image (smaller for CPU)
            base_result = await self._generate_base_image_cpu(job)
            if not base_result["success"]:
                return base_result
                
            job.base_image_path = base_result["image_path"]
            job.generation_time = base_result["generation_time"]
            
            # Step 2: CPU-based upscaling
            upscale_result = await self._upscale_image_cpu(job)
            if not upscale_result["success"]:
                return upscale_result
                
            job.upscaled_image_path = upscale_result["image_path"]
            job.upscaling_time = upscale_result["upscaling_time"]
            
            # Step 3: Resize to exact POD dimensions
            final_result = await self._resize_to_pod_dimensions(job)
            if not final_result["success"]:
                return final_result
                
            job.final_image_path = final_result["image_path"]
            job.total_time = time.time() - start_time
            job.status = "completed"
            self.total_processed += 1
            
            # Track peak memory
            memory_after = self.get_system_memory_info()
            job.memory_peak_mb = (memory_after["used_gb"] - memory_before["used_gb"]) * 1024
            
            logger.info(
                f"Completed CPU job {job.job_id}: "
                f"total={job.total_time:.1f}s, "
                f"memory_delta={job.memory_peak_mb:.1f}MB"
            )
            
            return {
                "success": True,
                "job_id": job.job_id,
                "final_image_path": job.final_image_path,
                "performance": {
                    "generation_time": job.generation_time,
                    "upscaling_time": job.upscaling_time,
                    "total_time": job.total_time,
                    "memory_peak_mb": job.memory_peak_mb
                }
            }
            
        except Exception as e:
            job.status = "failed"
            job.total_time = time.time() - start_time
            logger.error(f"CPU job {job.job_id} failed: {e}")
            return {"success": False, "error": str(e)}
            
    async def _generate_base_image_cpu(self, job: CPUProcessingJob) -> Dict:
        """Generate base image using CPU-optimized settings"""
        
        start_time = time.time()
        
        try:
            # For CPU, start with smaller resolution
            base_size = self.config.base_resolution
            
            # Simulate CPU image generation (would integrate with your SD model)
            logger.info(f"Generating {base_size}x{base_size} base image on CPU for job {job.job_id}")
            
            # Simulate processing time (CPU is slower)
            processing_time = 45  # 45 seconds for CPU vs 15 for GPU
            await asyncio.sleep(2)  # Simulate async processing
            
            # Create placeholder path
            base_path = f"cpu_generated/{job.job_id}_base_{base_size}x{base_size}.png"
            
            generation_time = time.time() - start_time
            
            return {
                "success": True,
                "image_path": base_path,
                "generation_time": processing_time,
                "resolution": f"{base_size}x{base_size}"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    async def _upscale_image_cpu(self, job: CPUProcessingJob) -> Dict:
        """Upscale image using CPU-optimized methods"""
        
        start_time = time.time()
        
        try:
            target_width, target_height = job.final_dimensions
            
            logger.info(f"CPU upscaling to {target_width}x{target_height} for job {job.job_id}")
            
            # For CPU processing, we might use traditional upscaling methods
            # or lighter AI models. Simulate with longer processing time.
            
            processing_time = 90  # 90 seconds for CPU upscaling vs 30 for GPU
            await asyncio.sleep(3)  # Simulate processing
            
            # Create upscaled image path
            upscale_path = f"cpu_generated/{job.job_id}_upscaled_{target_width}x{target_height}.png"
            
            upscaling_time = time.time() - start_time
            
            return {
                "success": True,
                "image_path": upscale_path,
                "upscaling_time": processing_time,
                "final_dimensions": f"{target_width}x{target_height}"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    async def _resize_to_pod_dimensions(self, job: CPUProcessingJob) -> Dict:
        """Final resize to exact POD specifications"""
        
        try:
            target_width, target_height = job.final_dimensions
            
            # Simulate final optimization for POD provider
            final_path = f"cpu_generated/{job.job_id}_final_{job.provider}_{job.product_type}_{target_width}x{target_height}.png"
            
            logger.info(f"Final POD optimization for {job.provider} {job.product_type}: {target_width}x{target_height}")
            
            return {
                "success": True,
                "image_path": final_path,
                "provider": job.provider,
                "product_type": job.product_type,
                "dimensions": f"{target_width}x{target_height}",
                "dpi": 300
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
            
    def get_stats(self) -> Dict:
        """Get processing statistics"""
        memory_info = self.get_system_memory_info()
        cpu_usage = self.get_cpu_usage()
        
        return {
            "total_processed": self.total_processed,
            "active_jobs": len(self.active_jobs),
            "system_memory": memory_info,
            "cpu_usage_percent": cpu_usage,
            "current_memory_mb": self.current_memory_mb,
            "peak_memory_mb": self.peak_memory_mb,
            "queue_size": self.job_queue.qsize()
        }

class CPUPODProcessor:
    """
    CPU-optimized POD processor for systems without GPU
    Handles the complete workflow from trending topics to final images
    """
    
    def __init__(self):
        self.memory_manager = CPUMemoryManager()
        self.processing_stats = {
            "total_campaigns": 0,
            "total_products": 0,
            "successful_products": 0,
            "failed_products": 0,
            "total_processing_time": 0
        }
        
    async def process_campaign_cpu(self, campaign_data: Dict) -> str:
        """Process a complete POD campaign on CPU"""
        
        campaign_id = f"cpu_campaign_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        logger.info(f"Starting CPU campaign processing: {campaign_id}")
        
        # Extract campaign info
        trending_topics = campaign_data.get("trending_topics", [])
        campaigns = campaign_data.get("campaigns", [])
        
        self.processing_stats["total_campaigns"] += len(campaigns)
        
        # Create CPU processing jobs
        jobs = []
        for campaign in campaigns:
            campaign_jobs = await self._create_cpu_jobs(campaign, campaign_id, trending_topics)
            jobs.extend(campaign_jobs)
            
        logger.info(f"Created {len(jobs)} CPU processing jobs for campaign {campaign_id}")
        self.processing_stats["total_products"] += len(jobs)
        
        # Process jobs in CPU-optimized batches
        batch_size = 2  # Conservative for CPU
        results = []
        
        for i in range(0, len(jobs), batch_size):
            batch = jobs[i:i + batch_size]
            logger.info(f"Processing CPU batch {i//batch_size + 1}: {len(batch)} jobs")
            
            batch_results = await self.memory_manager.process_job_batch(batch)
            results.extend(batch_results)
            
            # Add delay between batches to prevent CPU overheating
            if i + batch_size < len(jobs):
                await asyncio.sleep(10)
                
        # Process results
        successful = sum(1 for r in results if r.get("success", False))
        failed = len(results) - successful
        
        self.processing_stats["successful_products"] += successful
        self.processing_stats["failed_products"] += failed
        
        logger.info(
            f"CPU campaign {campaign_id} completed: "
            f"{successful} successful, {failed} failed"
        )
        
        return campaign_id
        
    async def _create_cpu_jobs(self, campaign: Dict, campaign_id: str, trending_topics: List[str]) -> List[CPUProcessingJob]:
        """Create CPU processing jobs for a campaign"""
        jobs = []
        
        # Select trending topic
        topic = self._select_trending_topic(campaign, trending_topics)
        
        # Generate satirical concept for CPU processing
        concept = await self._generate_satirical_concept_cpu(topic, campaign)
        
        # Create jobs for different providers and products
        providers = campaign.get("providers", ["printify"])
        products = campaign.get("products", ["tshirt"])
        
        for provider in providers:
            for product_type in products:
                job = CPUProcessingJob(
                    job_id=f"{campaign_id}_{provider}_{product_type}_{len(jobs)}",
                    campaign_id=campaign_id,
                    provider=provider,
                    product_type=product_type,
                    prompt=concept["prompt"],
                    final_dimensions=self._get_product_dimensions(provider, product_type)
                )
                jobs.append(job)
                
        return jobs
        
    def _select_trending_topic(self, campaign: Dict, trending_topics: List[str]) -> str:
        """Select appropriate trending topic"""
        if not trending_topics:
            return "trending topic"
            
        # Simple selection based on campaign keywords
        campaign_keywords = campaign.get("keywords", [])
        
        for topic in trending_topics:
            topic_lower = topic.lower()
            for keyword in campaign_keywords:
                if keyword.lower() in topic_lower:
                    return topic
                    
        return trending_topics[0]
        
    async def _generate_satirical_concept_cpu(self, topic: str, campaign: Dict) -> Dict:
        """Generate satirical concept optimized for CPU processing"""
        
        # Simpler prompts for CPU processing to reduce computation
        base_prompts = {
            "christmas": "funny christmas cat wearing santa hat, simple design, bold colors",
            "winter": "snowman with sunglasses, winter humor, minimalist style",
            "holiday": "holiday shopping chaos, funny meme style, simple graphics",
            "default": "funny cartoon character, meme style, simple design"
        }
        
        # Select based on topic
        topic_lower = topic.lower()
        selected_prompt = base_prompts["default"]
        
        for key, prompt in base_prompts.items():
            if key in topic_lower:
                selected_prompt = prompt
                break
                
        return {
            "topic": topic,
            "prompt": selected_prompt,
            "style": "cpu_optimized",
            "complexity": "low"
        }
        
    def _get_product_dimensions(self, provider: str, product_type: str) -> Tuple[int, int]:
        """Get exact dimensions for provider and product type"""
        specs = {
            "printify": {
                "tshirt": (4500, 5400),
                "hoodie": (4500, 6000),
                "mug": (2700, 1200),
            },
            "printful": {
                "tshirt": (3600, 4800),
                "hoodie": (4200, 5400),
                "mug": (2700, 1200),
            },
            "gelato": {
                "tshirt": (4500, 5400),
                "hoodie": (4500, 6000),
                "mug": (2700, 1200),
            }
        }
        
        return specs.get(provider, {}).get(product_type, (4500, 5400))
        
    def get_performance_report(self) -> Dict:
        """Get comprehensive performance report"""
        memory_stats = self.memory_manager.get_stats()
        
        return {
            "processing_stats": self.processing_stats,
            "memory_stats": memory_stats,
            "efficiency_metrics": {
                "success_rate": self.processing_stats["successful_products"] / max(1, self.processing_stats["total_products"]),
                "avg_processing_time": self.processing_stats["total_processing_time"] / max(1, self.processing_stats["successful_products"]),
                "memory_efficiency": "cpu_optimized"
            },
            "recommendations": [
                "Use CPU-optimized models (smaller architectures)",
                "Process during off-peak hours for better performance",
                "Consider upgrading to GPU for higher throughput",
                "Monitor system temperature during intensive processing"
            ]
        }

# Example usage and testing
async def test_cpu_pod_processor():
    """Test the CPU POD processor"""
    
    print("🚀 TESTING CPU POD PROCESSOR")
    print("=" * 50)
    
    processor = CPUPODProcessor()
    
    # Test campaign data
    campaign_data = {
        "campaigns": [
            {
                "id": "cpu_test_1",
                "keywords": ["christmas", "holiday"],
                "providers": ["printify", "printful"],
                "products": ["tshirt"]
            },
            {
                "id": "cpu_test_2", 
                "keywords": ["winter", "snow"],
                "providers": ["printify"],
                "products": ["tshirt", "mug"]
            }
        ],
        "trending_topics": [
            "Christmas shopping hits record high",
            "Winter storm approaches",
            "Holiday travel chaos"
        ]
    }
    
    print("Processing CPU campaign...")
    start_time = time.time()
    
    campaign_id = await processor.process_campaign_cpu(campaign_data)
    
    processing_time = time.time() - start_time
    
    # Get performance report
    report = processor.get_performance_report()
    
    print(f"\n📊 Campaign Results:")
    print(f"   Campaign ID: {campaign_id}")
    print(f"   Processing time: {processing_time:.1f}s")
    print(f"   Total products: {report['processing_stats']['total_products']}")
    print(f"   Successful: {report['processing_stats']['successful_products']}")
    print(f"   Failed: {report['processing_stats']['failed_products']}")
    print(f"   Success rate: {report['efficiency_metrics']['success_rate']*100:.1f}%")
    
    print(f"\n💡 System Recommendations:")
    for rec in report["recommendations"]:
        print(f"   • {rec}")
        
    return campaign_id, report

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("🎯 CPU POD Memory Management System")
    print("Optimized for systems running SD models on CPU")
    print("=" * 60)
    
    # Run test
    asyncio.run(test_cpu_pod_processor())