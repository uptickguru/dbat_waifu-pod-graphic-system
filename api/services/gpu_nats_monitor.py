import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, Optional
import nats
from nats.aio.client import Client as NATSClient
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class GPUStatusMessage:
    """Message format for GPU status updates"""
    gpu_id: str
    gpu_name: str
    gpu_type: str
    host: str
    status: str  # 'idle', 'busy', 'error'
    memory_used_gb: float
    memory_total_gb: float
    gpu_utilization_percent: float
    current_job_id: Optional[str]
    temperature_celsius: Optional[float]
    power_draw_watts: Optional[float]
    timestamp: datetime
    
    def to_json(self) -> str:
        """Convert to JSON for NATS messaging"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        return json.dumps(data)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'GPUStatusMessage':
        """Create from JSON"""
        data = json.loads(json_str)
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)

class GPUMonitorAgent:
    """Agent that runs on each GPU machine and reports status via NATS"""
    
    def __init__(self, gpu_id: str, gpu_name: str, gpu_type: str, nats_url: str = "nats://localhost:4222"):
        self.gpu_id = gpu_id
        self.gpu_name = gpu_name
        self.gpu_type = gpu_type
        self.nats_url = nats_url
        self.nc: Optional[NATSClient] = None
        self.reporting_interval = 10  # seconds
        self.is_running = False
        
        # Get hostname
        import socket
        self.hostname = socket.gethostname()
        
    async def connect_to_nats(self):
        """Connect to NATS server"""
        try:
            self.nc = await nats.connect(self.nats_url)
            logger.info(f"GPU Monitor {self.gpu_id} connected to NATS")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to NATS: {e}")
            return False
    
    async def get_gpu_metrics(self) -> Optional[Dict]:
        """Get current GPU metrics using nvidia-smi"""
        try:
            import subprocess
            
            # Get comprehensive GPU metrics
            cmd = [
                "nvidia-smi",
                "--query-gpu=memory.used,memory.total,utilization.gpu,temperature.gpu,power.draw",
                "--format=csv,noheader,nounits"
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                output = result.stdout.strip()
                if output:
                    parts = output.split(', ')
                    return {
                        'memory_used_mb': float(parts[0]),
                        'memory_total_mb': float(parts[1]),
                        'gpu_utilization': float(parts[2]),
                        'temperature': float(parts[3]) if parts[3] != '[N/A]' else None,
                        'power_draw': float(parts[4]) if parts[4] != '[N/A]' else None
                    }
        except Exception as e:
            logger.error(f"Error getting GPU metrics: {e}")
            
        return None
    
    async def check_current_job(self) -> Optional[str]:
        """Check if there's a current job running on this GPU"""
        try:
            # Look for Python processes that might be running SD generation
            cmd = "ps aux | grep -E '(python|python3).*sd|stable-diffusion' | grep -v grep"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            
            if result.stdout.strip():
                # Extract job ID from process if possible
                # This is a simplified version - you'd implement proper job tracking
                lines = result.stdout.strip().split('\n')
                for line in lines:
                    if 'job_id=' in line:
                        # Extract job ID from command line
                        parts = line.split()
                        for part in parts:
                            if 'job_id=' in part:
                                return part.split('=')[1]
            return None
            
        except Exception as e:
            logger.error(f"Error checking current job: {e}")
            return None
    
    async def report_status(self):
        """Report GPU status to NATS"""
        if not self.nc:
            logger.error("NATS not connected")
            return
            
        try:
            metrics = await self.get_gpu_metrics()
            current_job = await self.check_current_job()
            
            if metrics:
                # Determine status
                memory_used_gb = metrics['memory_used_mb'] / 1024
                memory_total_gb = metrics['memory_total_mb'] / 1024
                gpu_utilization = metrics['gpu_utilization']
                
                # Smart status detection
                if gpu_utilization > 15 or memory_used_gb > 3.0:  # 3GB threshold
                    status = "busy"
                elif gpu_utilization > 5 or memory_used_gb > 1.0:
                    status = "light_load"
                else:
                    status = "idle"
                
                message = GPUStatusMessage(
                    gpu_id=self.gpu_id,
                    gpu_name=self.gpu_name,
                    gpu_type=self.gpu_type,
                    host=self.hostname,
                    status=status,
                    memory_used_gb=memory_used_gb,
                    memory_total_gb=memory_total_gb,
                    gpu_utilization_percent=gpu_utilization,
                    current_job_id=current_job,
                    temperature_celsius=metrics.get('temperature'),
                    power_draw_watts=metrics.get('power_draw'),
                    timestamp=datetime.now()
                )
                
                # Publish to NATS
                subject = f"gpu.status.{self.gpu_id}"
                await self.nc.publish(subject, message.to_json().encode())
                
                logger.info(f"Reported {self.gpu_id} status: {status} (util: {gpu_utilization}%, mem: {memory_used_gb:.1f}GB)")
                
                # Special alert for idle GPUs (money-making opportunity!)
                if status == "idle":
                    await self.send_idle_alert()
                    
        except Exception as e:
            logger.error(f"Error reporting GPU status: {e}")
    
    async def send_idle_alert(self):
        """Send immediate alert when GPU becomes idle"""
        try:
            alert_message = {
                'gpu_id': self.gpu_id,
                'alert_type': 'gpu_idle',
                'message': f'GPU {self.gpu_name} is idle and available for work!',
                'timestamp': datetime.now().isoformat()
            }
            
            await self.nc.publish("gpu.alerts.idle", json.dumps(alert_message).encode())
            logger.info(f"Sent idle alert for GPU {self.gpu_id}")
            
        except Exception as e:
            logger.error(f"Error sending idle alert: {e}")
    
    async def start_monitoring(self):
        """Start continuous monitoring and reporting"""
        self.is_running = True
        
        # Connect to NATS
        if not await self.connect_to_nats():
            return
            
        logger.info(f"Starting GPU monitor agent for {self.gpu_id}")
        
        # Report initial status
        await self.report_status()
        
        # Continuous monitoring loop
        while self.is_running:
            try:
                await self.report_status()
                await asyncio.sleep(self.reporting_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(5)  # Shorter sleep on error
    
    async def stop_monitoring(self):
        """Stop monitoring"""
        self.is_running = False
        if self.nc:
            await self.nc.close()
            logger.info(f"Stopped GPU monitor agent for {self.gpu_id}")

class GPUSchedulerListener:
    """Listens to GPU status updates and manages scheduling"""
    
    def __init__(self, nats_url: str = "nats://localhost:4222"):
        self.nats_url = nats_url
        self.nc: Optional[NATSClient] = None
        self.gpu_status: Dict[str, GPUStatusMessage] = {}
        self.idle_gpu_queue: List[str] = []  # Queue of idle GPU IDs
        
    async def connect_to_nats(self):
        """Connect to NATS and subscribe to GPU updates"""
        try:
            self.nc = await nats.connect(self.nats_url)
            
            # Subscribe to all GPU status updates
            await self.nc.subscribe("gpu.status.>", cb=self.handle_gpu_status_update)
            
            # Subscribe to idle alerts
            await self.nc.subscribe("gpu.alerts.idle", cb=self.handle_idle_alert)
            
            logger.info("Connected to NATS and subscribed to GPU updates")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to NATS: {e}")
            return False
    
    async def handle_gpu_status_update(self, msg):
        """Handle incoming GPU status updates"""
        try:
            subject = msg.subject.decode()
            gpu_id = subject.split('.')[-1]
            
            status_msg = GPUStatusMessage.from_json(msg.data.decode())
            self.gpu_status[gpu_id] = status_msg
            
            logger.debug(f"Updated status for GPU {gpu_id}: {status_msg.status}")
            
            # Update idle queue
            if status_msg.status == "idle":
                if gpu_id not in self.idle_gpu_queue:
                    self.idle_gpu_queue.append(gpu_id)
                    logger.info(f"GPU {gpu_id} added to idle queue")
            else:
                if gpu_id in self.idle_gpu_queue:
                    self.idle_gpu_queue.remove(gpu_id)
                    logger.info(f"GPU {gpu_id} removed from idle queue")
                    
        except Exception as e:
            logger.error(f"Error handling GPU status update: {e}")
    
    async def handle_idle_alert(self, msg):
        """Handle immediate idle alerts"""
        try:
            alert_data = json.loads(msg.data.decode())
            gpu_id = alert_data['gpu_id']
            
            logger.info(f"Received idle alert for GPU {gpu_id} - immediate scheduling opportunity!")
            
            # Trigger immediate job assignment for this GPU
            await self.assign_work_to_idle_gpu(gpu_id)
            
        except Exception as e:
            logger.error(f"Error handling idle alert: {e}")
    
    async def assign_work_to_idle_gpu(self, gpu_id: str):
        """Immediately assign work to an idle GPU"""
        try:
            if gpu_id not in self.gpu_status:
                logger.warning(f"No status data for GPU {gpu_id}")
                return
                
            gpu_status = self.gpu_status[gpu_id]
            
            # Check if GPU is still idle
            if gpu_status.status != "idle":
                logger.info(f"GPU {gpu_id} is no longer idle, skipping assignment")
                return
            
            # Here you would integrate with your job queue system
            # For now, we'll log the opportunity
            logger.info(f"GPU {gpu_id} is idle and ready for immediate work assignment!")
            logger.info(f"GPU specs: {gpu_status.gpu_type}, Memory: {gpu_status.memory_total_gb}GB")
            
            # Send message to job scheduler to assign work immediately
            assignment_message = {
                'gpu_id': gpu_id,
                'gpu_type': gpu_status.gpu_type,
                'available_memory_gb': gpu_status.memory_total_gb - gpu_status.memory_used_gb,
                'urgency': 'immediate',
                'timestamp': datetime.now().isoformat()
            }
            
            if self.nc:
                await self.nc.publish("scheduler.assign.immediate", json.dumps(assignment_message).encode())
                
        except Exception as e:
            logger.error(f"Error assigning work to idle GPU {gpu_id}: {e}")
    
    def get_idle_gpus(self, limit: int = 10) -> List[str]:
        """Get list of available idle GPUs"""
        return self.idle_gpu_queue[:limit]
    
    def get_gpu_status(self, gpu_id: str) -> Optional[GPUStatusMessage]:
        """Get current status of a specific GPU"""
        return self.gpu_status.get(gpu_id)
    
    async def start_listening(self):
        """Start listening to GPU updates"""
        if not await self.connect_to_nats():
            return
            
        logger.info("GPU Scheduler Listener started - waiting for GPU status updates")
        
        # Keep the connection alive
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Shutting down GPU scheduler listener")
        finally:
            if self.nc:
                await self.nc.close()

# Example usage and setup
async def setup_gpu_monitoring():
    """Set up the complete GPU monitoring system"""
    
    # Start the scheduler listener (runs on main server)
    listener = GPUSchedulerListener()
    listener_task = asyncio.create_task(listener.start_listening())
    
    # Example: Start monitor agents (would run on each GPU machine)
    # In production, these would be separate processes/services
    
    agents = []
    
    # RTX 2060 monitor agent
    rtx_agent = GPUMonitorAgent(
        gpu_id="rtx2060_main",
        gpu_name="RTX 2060",
        gpu_type="RTX2060"
    )
    agents.append(asyncio.create_task(rtx_agent.start_monitoring()))
    
    # A5000 monitor agent
    a5000_agent = GPUMonitorAgent(
        gpu_id="a5000_rental",
        gpu_name="A5000 Rental",
        gpu_type="A5000"
    )
    agents.append(asyncio.create_task(a5000_agent.start_monitoring()))
    
    logger.info("GPU monitoring system setup complete!")
    
    # Wait for all tasks
    await asyncio.gather(listener_task, *agents)

if __name__ == "__main__":
    asyncio.run(setup_gpu_monitoring())