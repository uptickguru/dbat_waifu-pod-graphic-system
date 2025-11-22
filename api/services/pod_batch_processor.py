"""
Batch Processing Integration for POD Image Generation
Connects GPU memory management with POD campaign processing
"""

import asyncio
import logging
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path

from gpu_memory_manager import GPUMemoryManager, ImageProcessingJob, GPUMemoryConfig
from pod_image_optimizer import PODImageOptimizer, PODProvider, ProductType

logger = logging.getLogger(__name__)

@dataclass
class BatchCampaign:
    """Represents a batch of POD campaigns to process"""
    batch_id: str
    campaign_ids: List[str]
    trending_topics: List[str]
    provider_configs: Dict[str, Dict]
    created_at: datetime
    status: str = "pending"
    processed_count: int = 0
    total_products: int = 0

class PODBatchProcessor:
    """
    Batch processing system for POD campaigns
    Handles 5-10 images at a time to manage GPU memory efficiently
    """
    
    def __init__(self, gpu_config: GPUMemoryConfig = None):
        self.gpu_config = gpu_config or GPUMemoryConfig()
        self.memory_manager = GPUMemoryManager(self.gpu_config)
        self.image_optimizer = PODImageOptimizer()
        
        # Batch tracking
        self.active_batches: Dict[str, BatchCampaign] = {}
        self.processing_stats = {
            "total_batches": 0,
            "total_campaigns": 0,
            "total_products": 0,
            "failed_products": 0,
            "peak_memory_mb": 0
        }
        
        # Provider configurations for batch processing
        self.provider_priorities = {
            "printify": 1,    # Highest priority - best API
            "printful": 2,    # Second priority
            "gelato": 3       # Third priority
        }
        
    async def start(self):
        """Start the batch processor"""
        logger.info("Starting POD Batch Processor")
        await self.memory_manager.start()
        
    async def stop(self):
        """Stop the batch processor"""
        logger.info("Stopping POD Batch Processor")
        await self.memory_manager.stop()
        
    async def process_campaign_batch(self, campaign_data: Dict) -> str:
        """
        Process a batch of campaigns with GPU memory management
        
        Args:
            campaign_data: {
                "campaigns": [...],
                "trending_topics": [...],
                "providers": ["printify", "printful", "gelato"]
            }
        """
        
        batch_id = f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create batch campaign
        batch = BatchCampaign(
            batch_id=batch_id,
            campaign_ids=[c["id"] for c in campaign_data["campaigns"]],
            trending_topics=campaign_data["trending_topics"],
            provider_configs={},
            created_at=datetime.now(),
            total_products=self._calculate_total_products(campaign_data)
        )
        
        self.active_batches[batch_id] = batch
        self.processing_stats["total_batches"] += 1
        self.processing_stats["total_campaigns"] += len(batch.campaign_ids)
        
        logger.info(f"Created batch {batch_id} with {len(batch.campaign_ids)} campaigns")
        
        # Process campaigns in batches of 5-10 images
        await self._process_batch_campaigns(batch, campaign_data)
        
        return batch_id
        
    def _calculate_total_products(self, campaign_data: Dict) -> int:
        """Calculate total number of products to be created"""
        total = 0
        for campaign in campaign_data["campaigns"]:
            providers = campaign_data.get("providers", ["printify"])
            products_per_campaign = len(campaign.get("products", ["tshirt"]))
            total += len(providers) * products_per_campaign
        return total
        
    async def _process_batch_campaigns(self, batch: BatchCampaign, campaign_data: Dict):
        """Process campaigns in memory-managed batches"""
        
        batch.status = "processing"
        
        # Create all image processing jobs
        jobs = []
        for campaign in campaign_data["campaigns"]:
            campaign_jobs = await self._create_campaign_jobs(campaign, batch)
            jobs.extend(campaign_jobs)
            
        logger.info(f"Created {len(jobs)} image processing jobs for batch {batch.batch_id}")
        
        # Submit jobs to GPU memory manager (processes 5 at a time)
        job_ids = []
        for job in jobs:
            job_id = await self.memory_manager.submit_job(job)
            job_ids.append(job_id)
            
        # Monitor processing progress
        await self._monitor_batch_progress(batch, job_ids)
        
    async def _create_campaign_jobs(self, campaign: Dict, batch: BatchCampaign) -> List[ImageProcessingJob]:
        """Create image processing jobs for a single campaign"""
        jobs = []
        
        # Get trending topics for this campaign
        topic = self._select_trending_topic(campaign, batch.trending_topics)
        
        # Generate satirical concept (this would integrate with your AI system)
        concept = await self._generate_satirical_concept(topic, campaign)
        
        # Create jobs for each provider and product combination
        providers = campaign.get("providers", ["printify"])
        products = campaign.get("products", ["tshirt"])
        
        for provider in providers:
            for product_type in products:
                job = ImageProcessingJob(
                    job_id=f"{batch.batch_id}_{campaign['id']}_{provider}_{product_type}",
                    campaign_id=campaign["id"],
                    provider=provider,
                    product_type=product_type,
                    final_dimensions=self._get_product_dimensions(provider, product_type)
                )
                jobs.append(job)
                
        return jobs
        
    def _select_trending_topic(self, campaign: Dict, trending_topics: List[str]) -> str:
        """Select appropriate trending topic for campaign"""
        # Simple selection - in production, use more sophisticated matching
        campaign_keywords = campaign.get("keywords", [])
        
        for topic in trending_topics:
            topic_lower = topic.lower()
            for keyword in campaign_keywords:
                if keyword.lower() in topic_lower:
                    return topic
                    
        # Default to first topic if no match
        return trending_topics[0] if trending_topics else "trending"
        
    async def _generate_satirical_concept(self, topic: str, campaign: Dict) -> Dict:
        """Generate satirical concept for trending topic"""
        # This would integrate with your AI system (ChatGPT/Gemini)
        # For now, return a mock concept
        
        concept = {
            "topic": topic,
            "satirical_angle": f"funny_take_on_{topic}",
            "visual_elements": ["bold_colors", "meme_style", "text_overlay"],
            "target_audience": campaign.get("audience", "general"),
            "style": "satirical_humor"
        }
        
        return concept
        
    def _get_product_dimensions(self, provider: str, product_type: str) -> tuple:
        """Get exact dimensions for provider and product type"""
        # Use your existing POD specs
        specs = {
            "printify": {
                "tshirt": (4500, 5400),      # 15" x 18" @ 300 DPI
                "hoodie": (4500, 6000),      # 15" x 20" @ 300 DPI
                "mug": (2700, 1200),         # 9" x 4" @ 300 DPI
            },
            "printful": {
                "tshirt": (3600, 4800),      # 12" x 16" @ 300 DPI
                "hoodie": (4200, 5400),      # 14" x 18" @ 300 DPI
                "mug": (2700, 1200),         # 9" x 4" @ 300 DPI
            },
            "gelato": {
                "tshirt": (4500, 5400),      # 15" x 18" @ 300 DPI
                "hoodie": (4500, 6000),      # 15" x 20" @ 300 DPI
                "mug": (2700, 1200),         # 9" x 4" @ 300 DPI
            }
        }
        
        return specs.get(provider, {}).get(product_type, (4500, 5400))
        
    async def _monitor_batch_progress(self, batch: BatchCampaign, job_ids: List[str]):
        """Monitor progress of batch processing"""
        
        logger.info(f"Monitoring batch {batch.batch_id} with {len(job_ids)} jobs")
        
        completed = 0
        failed = 0
        
        while completed + failed < len(job_ids):
            # Check job statuses
            current_stats = self.memory_manager.get_stats()
            
            # Count completed jobs
            completed_jobs = [
                job_id for job_id in job_ids
                if self.memory_manager.active_jobs.get(job_id, {}).get("status") == "completed"
            ]
            
            failed_jobs = [
                job_id for job_id in job_ids
                if self.memory_manager.active_jobs.get(job_id, {}).get("status") == "failed"
            ]
            
            completed = len(completed_jobs)
            failed = len(failed_jobs)
            
            # Update stats
            self.processing_stats["total_products"] += completed
            self.processing_stats["failed_products"] += failed
            self.processing_stats["peak_memory_mb"] = max(
                self.processing_stats["peak_memory_mb"],
                current_stats["peak_memory_mb"]
            )
            
            # Update batch progress
            batch.processed_count = completed + failed
            
            logger.info(
                f"Batch {batch.batch_id} progress: "
                f"{completed}/{len(job_ids)} completed, "
                f"{failed} failed, "
                f"GPU memory: {current_stats['current_memory_mb']:.1f}MB"
            )
            
            await asyncio.sleep(5)  # Check every 5 seconds
            
        # Batch completed
        batch.status = "completed"
        
        logger.info(
            f"Batch {batch.batch_id} completed: "
            f"{completed} successful, {failed} failed"
        )
        
    def get_batch_status(self, batch_id: str) -> Dict:
        """Get status of a specific batch"""
        batch = self.active_batches.get(batch_id)
        if not batch:
            return {"error": "Batch not found"}
            
        current_stats = self.memory_manager.get_stats()
        
        return {
            "batch_id": batch_id,
            "status": batch.status,
            "campaigns": len(batch.campaign_ids),
            "total_products": batch.total_products,
            "processed_count": batch.processed_count,
            "progress_percentage": (batch.processed_count / batch.total_products * 100) if batch.total_products > 0 else 0,
            "created_at": batch.created_at.isoformat(),
            "gpu_memory": {
                "current_mb": current_stats["current_memory_mb"],
                "peak_mb": current_stats["peak_memory_mb"],
                "available_mb": current_stats["available_gpu_memory"]
            }
        }
        
    def get_processing_stats(self) -> Dict:
        """Get overall processing statistics"""
        current_stats = self.memory_manager.get_stats()
        
        return {
            **self.processing_stats,
            "gpu_memory": {
                "current_mb": current_stats["current_memory_mb"],
                "peak_mb": current_stats["peak_memory_mb"],
                "available_mb": current_stats["available_gpu_memory"]
            },
            "active_batches": len(self.active_batches),
            "queue_size": current_stats["queue_size"]
        }
        
    async def optimize_memory_usage(self):
        """Optimize memory usage for better performance"""
        logger.info("Optimizing GPU memory usage")
        
        # Get current stats
        stats = self.memory_manager.get_stats()
        
        # Adjust batch size based on memory usage
        if stats["current_memory_mb"] > self.gpu_config.max_memory_gb * 1024 * 0.8:
            # Reduce batch size if memory usage is high
            new_batch_size = max(1, self.gpu_config.max_batch_size - 1)
            logger.info(f"Reducing batch size to {new_batch_size} due to high memory usage")
            
        elif stats["current_memory_mb"] < self.gpu_config.max_memory_gb * 1024 * 0.4:
            # Increase batch size if memory usage is low
            new_batch_size = min(10, self.gpu_config.max_batch_size + 1)
            logger.info(f"Increasing batch size to {new_batch_size} due to low memory usage")
            
        # Force cleanup
        await self.memory_manager._emergency_cleanup()
        
        logger.info("Memory optimization completed")

# Example usage and testing
async def test_batch_processor():
    """Test the batch processor with sample data"""
    
    # Create batch processor
    processor = PODBatchProcessor()
    await processor.start()
    
    # Sample campaign data
    campaign_data = {
        "campaigns": [
            {
                "id": "campaign_1",
                "keywords": ["christmas", "holiday", "gift"],
                "providers": ["printify", "printful"],
                "products": ["tshirt", "hoodie"]
            },
            {
                "id": "campaign_2", 
                "keywords": ["winter", "snow", "cold"],
                "providers": ["printify"],
                "products": ["tshirt", "mug"]
            }
        ],
        "trending_topics": [
            "Christmas shopping hits record high",
            "Winter storm approaches",
            "Holiday travel chaos"
        ],
        "providers": ["printify", "printful", "gelato"]
    }
    
    # Process batch
    batch_id = await processor.process_campaign_batch(campaign_data)
    
    # Monitor progress
    for _ in range(12):  # Monitor for 60 seconds
        status = processor.get_batch_status(batch_id)
        print(f"Batch status: {status}")
        
        if status["status"] == "completed":
            break
            
        await asyncio.sleep(5)
    
    # Get final stats
    final_stats = processor.get_processing_stats()
    print(f"Final processing stats: {final_stats}")
    
    # Stop processor
    await processor.stop()
    
    return batch_id, final_stats

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run test
    asyncio.run(test_batch_processor())