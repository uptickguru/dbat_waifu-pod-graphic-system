import asyncio
import psutil
import subprocess
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GPUStatus(Enum):
    IDLE = "idle"
    BUSY = "busy" 
    UNAVAILABLE = "unavailable"
    ERROR = "error"

class JobPriority(Enum):
    LOW = 1
    NORMAL = 5
    HIGH = 10
    URGENT = 20

@dataclass
class GPUResource:
    id: str
    name: str
    type: str  # 'RTX2060', 'A5000', 'A100', etc.
    host: str
    port: int
    max_memory_gb: float
    current_memory_usage_gb: float = 0.0
    status: GPUStatus = GPUStatus.IDLE
    last_heartbeat: datetime = None
    current_job_id: Optional[str] = None
    performance_score: float = 1.0  # Higher = faster/better
    cost_per_hour: float = 0.0  # For rental cost optimization
    
    def memory_utilization_percent(self) -> float:
        return (self.current_memory_usage_gb / self.max_memory_gb) * 100
    
    def is_available(self, required_memory_gb: float = 4.0) -> bool:
        """Check if GPU can handle new job"""
        if self.status != GPUStatus.IDLE:
            return False
        available_memory = self.max_memory_gb - self.current_memory_usage_gb
        return available_memory >= required_memory_gb

@dataclass
class GenerationJob:
    id: str
    channel_id: str
    prompt: str
    count: int
    priority: JobPriority
    estimated_gpu_memory_gb: float
    estimated_duration_minutes: int
    created_at: datetime
    gpu_requirements: Dict[str, any]  # specific GPU requirements
    status: str = "pending"
    assigned_gpu: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class GPUMonitor:
    """Monitors GPU health and utilization across multiple machines"""
    
    def __init__(self):
        self.gpus: Dict[str, GPUResource] = {}
        self.monitoring_active = True
        
    def add_gpu(self, gpu: GPUResource):
        """Register a new GPU resource"""
        self.gpus[gpu.id] = gpu
        logger.info(f"Added GPU: {gpu.name} ({gpu.type}) at {gpu.host}:{gpu.port}")
    
    async def check_gpu_status(self, gpu_id: str) -> GPUStatus:
        """Check if a specific GPU is busy or available"""
        gpu = self.gpus.get(gpu_id)
        if not gpu:
            return GPUStatus.UNAVAILABLE
            
        try:
            # Check if GPU is being used by other processes
            nvidia_smi_output = await self._run_remote_command(
                gpu.host, 
                "nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits"
            )
            
            if nvidia_smi_output:
                memory_used, memory_total, gpu_util = nvidia_smi_output.strip().split(', ')
                gpu.current_memory_usage_gb = float(memory_used) / 1024
                gpu_utilization = float(gpu_util)
                
                # Determine status based on utilization
                if gpu_utilization > 10 or gpu.current_memory_usage_gb > 2.0:  # 2GB threshold
                    gpu.status = GPUStatus.BUSY
                else:
                    gpu.status = GPUStatus.IDLE
                    
                gpu.last_heartbeat = datetime.now()
                return gpu.status
                
        except Exception as e:
            logger.error(f"Error checking GPU {gpu_id}: {e}")
            gpu.status = GPUStatus.ERROR
            return GPUStatus.ERROR
    
    async def _run_remote_command(self, host: str, command: str) -> Optional[str]:
        """Run command on remote machine via SSH"""
        try:
            # This would use SSH keys for authentication
            ssh_command = f"ssh -o ConnectTimeout=5 {host} '{command}'"
            result = subprocess.run(ssh_command, shell=True, capture_output=True, text=True, timeout=10)
            return result.stdout if result.returncode == 0 else None
        except Exception as e:
            logger.error(f"SSH command failed: {e}")
            return None
    
    async def monitor_all_gpus(self):
        """Continuous monitoring loop"""
        while self.monitoring_active:
            for gpu_id, gpu in self.gpus.items():
                try:
                    await self.check_gpu_status(gpu_id)
                    
                    # Log status changes
                    if gpu.status == GPUStatus.IDLE and gpu.current_job_id:
                        logger.info(f"GPU {gpu.name} became idle, was running job {gpu.current_job_id}")
                        gpu.current_job_id = None
                        
                except Exception as e:
                    logger.error(f"Error monitoring GPU {gpu_id}: {e}")
                    gpu.status = GPUStatus.ERROR
                    
            await asyncio.sleep(30)  # Check every 30 seconds

class GPUResourceScheduler:
    """Intelligent scheduler that keeps GPUs busy 24/7"""
    
    def __init__(self):
        self.monitor = GPUMonitor()
        self.job_queue: List[GenerationJob] = []
        self.active_jobs: Dict[str, GenerationJob] = {}
        self.scheduling_active = True
        
        # Priority multipliers for scheduling decisions
        self.priority_multipliers = {
            JobPriority.URGENT: 4.0,
            JobPriority.HIGH: 2.0,
            JobPriority.NORMAL: 1.0,
            JobPriority.LOW: 0.5
        }
    
    def add_job(self, job: GenerationJob):
        """Add a new generation job to the queue"""
        self.job_queue.append(job)
        # Sort by priority (highest first)
        self.job_queue.sort(key=lambda j: j.priority.value, reverse=True)
        logger.info(f"Added job {job.id} for channel {job.channel_id} ({job.count} images, priority: {job.priority.name})")
    
    def get_best_gpu_for_job(self, job: GenerationJob) -> Optional[GPUResource]:
        """Find the best available GPU for a job"""
        available_gpus = []
        
        for gpu in self.monitor.gpus.values():
            if gpu.is_available(job.estimated_gpu_memory_gb):
                # Calculate score based on performance and cost
                score = gpu.performance_score * self.priority_multipliers[job.priority]
                if gpu.cost_per_hour > 0:
                    # Prefer cheaper GPUs for lower priority jobs
                    cost_factor = 1.0 / (gpu.cost_per_hour + 1)
                    score *= cost_factor
                    
                available_gpus.append((gpu, score))
        
        # Return GPU with highest score
        if available_gpus:
            available_gpus.sort(key=lambda x: x[1], reverse=True)
            return available_gpus[0][0]
        
        return None
    
    async def schedule_jobs(self):
        """Main scheduling loop - keeps GPUs busy 24/7"""
        while self.scheduling_active:
            try:
                # Process queue
                for job in self.job_queue[:]:
                    gpu = self.get_best_gpu_for_job(job)
                    
                    if gpu:
                        # Assign job to GPU
                        success = await self.assign_job_to_gpu(job, gpu)
                        if success:
                            self.job_queue.remove(job)
                            self.active_jobs[job.id] = job
                            logger.info(f"Assigned job {job.id} to GPU {gpu.name}")
                    else:
                        # No GPU available, check if we should use idle-time generation
                        if job.priority == JobPriority.LOW:
                            logger.debug(f"No GPU available for low-priority job {job.id}, will retry")
                
                # Check for completed jobs
                await self.check_completed_jobs()
                
                # Fill idle time with stock image generation if no jobs
                await self.fill_idle_time()
                
            except Exception as e:
                logger.error(f"Error in scheduling loop: {e}")
                
            await asyncio.sleep(10)  # Schedule every 10 seconds
    
    async def assign_job_to_gpu(self, job: GenerationJob, gpu: GPUResource) -> bool:
        """Assign a job to a specific GPU"""
        try:
            # Update job status
            job.status = "assigned"
            job.assigned_gpu = gpu.id
            job.started_at = datetime.now()
            
            # Update GPU status
            gpu.status = GPUStatus.BUSY
            gpu.current_job_id = job.id
            
            # Send job to GPU via NATS or direct API call
            job_data = {
                'job_id': job.id,
                'channel_id': job.channel_id,
                'prompt': job.prompt,
                'count': job.count,
                'params': job.gpu_requirements
            }
            
            # This would send via NATS to the appropriate GPU machine
            # For now, we'll simulate the job starting
            logger.info(f"Sending job to GPU {gpu.host}:{gpu.port}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to assign job {job.id} to GPU {gpu.id}: {e}")
            job.status = "failed"
            return False
    
    async def check_completed_jobs(self):
        """Check for jobs that have completed"""
        completed_jobs = []
        
        for job_id, job in self.active_jobs.items():
            if job.status == "completed":
                completed_jobs.append(job)
                
                # Free up the GPU
                if job.assigned_gpu:
                    gpu = self.monitor.gpus.get(job.assigned_gpu)
                    if gpu:
                        gpu.status = GPUStatus.IDLE
                        gpu.current_job_id = None
        
        # Remove completed jobs
        for job in completed_jobs:
            del self.active_jobs[job.id]
            logger.info(f"Job {job.id} completed and removed from active jobs")
    
    async def fill_idle_time(self):
        """Generate stock images when GPUs are idle (money-making mode)"""
        idle_gpus = [gpu for gpu in self.monitor.gpus.values() if gpu.is_available()]
        
        if idle_gpus and not self.job_queue:
            # Create low-priority stock image jobs
            stock_prompts = [
                "professional business woman headshot, clean background, stock photo",
                "happy family picnic, sunny day, stock photography",
                "modern office workspace, laptop, coffee, professional",
                "healthy food flat lay, fresh vegetables, stock image"
            ]
            
            for i, gpu in enumerate(idle_gpus[:2]):  # Max 2 stock jobs at once
                stock_job = GenerationJob(
                    id=f"stock_idle_{int(time.time())}_{i}",
                    channel_id="stock_images",
                    prompt=random.choice(stock_prompts),
                    count=5,  # Small batches for stock
                    priority=JobPriority.LOW,
                    estimated_gpu_memory_gb=4.0,
                    estimated_duration_minutes=10,
                    created_at=datetime.now(),
                    gpu_requirements={'style': 'stock_photo', 'quality': 'high'}
                )
                
                self.add_job(stock_job)
                logger.info(f"Added idle-time stock generation job for GPU {gpu.name}")

class GPUSchedulerService:
    """Main service that orchestrates everything"""
    
    def __init__(self):
        self.scheduler = GPUResourceScheduler()
        self.setup_default_gpus()
        
    def setup_default_gpus(self):
        """Configure your GPU fleet"""
        # RTX 2060 Machine
        self.scheduler.monitor.add_gpu(GPUResource(
            id="rtx2060_main",
            name="RTX 2060 Main",
            type="RTX2060",
            host="rtx2060-machine.local",
            port=8080,
            max_memory_gb=6.0,
            cost_per_hour=0.50,  # Estimated cost
            performance_score=1.2
        ))
        
        # A5000 Rental
        self.scheduler.monitor.add_gpu(GPUResource(
            id="a5000_rental",
            name="A5000 Rental",
            type="A5000",
            host="a5000-rental.cloudgpu.com",
            port=8080,
            max_memory_gb=24.0,
            cost_per_hour=2.50,  # Rental cost
            performance_score=2.5
        ))
        
        # Future A100 for high-end
        self.scheduler.monitor.add_gpu(GPUResource(
            id="a100_premium",
            name="A100 Premium",
            type="A100",
            host="a100-premium.cloudgpu.com",
            port=8080,
            max_memory_gb=40.0,
            cost_per_hour=5.00,
            performance_score=4.0
        ))
    
    async def start(self):
        """Start the scheduler service"""
        logger.info("Starting GPU Resource Scheduler Service...")
        
        # Start monitoring and scheduling tasks
        monitor_task = asyncio.create_task(self.scheduler.monitor.monitor_all_gpus())
        scheduler_task = asyncio.create_task(self.scheduler.schedule_jobs())
        
        logger.info("GPU Scheduler Service started successfully!")
        logger.info("Monitoring GPUs and scheduling jobs to keep them busy 24/7")
        
        # Wait for tasks
        await asyncio.gather(monitor_task, scheduler_task)

# Usage example
if __name__ == "__main__":
    import random
    
    service = GPUSchedulerService()
    
    # Add some test jobs
    test_job = GenerationJob(
        id="test_waifu_batch_1",
        channel_id="curvy_queens",
        prompt="beautiful latina woman, curvy figure, confident pose, professional lighting",
        count=15,
        priority=JobPriority.HIGH,
        estimated_gpu_memory_gb=4.0,
        estimated_duration_minutes=20,
        created_at=datetime.now(),
        gpu_requirements={'style': 'realistic', 'resolution': '1024x1024'}
    )
    
    service.scheduler.add_job(test_job)
    
    # Start the service
    asyncio.run(service.start())