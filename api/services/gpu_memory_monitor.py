"""
GPU Memory Monitoring Dashboard
Real-time monitoring and optimization for large image processing
"""

import asyncio
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import threading
import psutil

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class MemoryMetrics:
    """GPU and system memory metrics"""
    timestamp: datetime
    gpu_used_mb: float
    gpu_total_mb: float
    gpu_utilization_percent: float
    system_ram_used_gb: float
    system_ram_total_gb: float
    cpu_percent: float
    active_processes: int
    memory_pressure: str  # "low", "medium", "high", "critical"

@dataclass
class ProcessingMetrics:
    """Image processing performance metrics"""
    timestamp: datetime
    images_processed: int
    avg_processing_time: float
    memory_per_image_mb: float
    success_rate: float
    current_batch_size: int
    queue_depth: int

class GPUMemoryMonitor:
    """
    Real-time GPU memory monitoring and optimization
    Provides alerts and automatic adjustments
    """
    
    def __init__(self, log_dir: str = "gpu_logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Metrics history
        self.memory_history: List[MemoryMetrics] = []
        self.processing_history: List[ProcessingMetrics] = []
        
        # Monitoring state
        self.is_monitoring = False
        self.monitor_thread = None
        self.metrics_lock = threading.Lock()
        
        # Alert thresholds
        self.alert_thresholds = {
            "gpu_memory_high": 0.85,      # 85% GPU memory usage
            "gpu_memory_critical": 0.95,  # 95% GPU memory usage
            "system_ram_high": 0.80,      # 80% system RAM usage
            "cpu_high": 0.90,             # 90% CPU usage
            "processing_slow": 30.0,      # 30 seconds per image
            "queue_backlog": 50           # 50+ items in queue
        }
        
        # Optimization recommendations
        self.recommendations = []
        self.last_optimization_check = datetime.now()
        
    def start_monitoring(self, interval_seconds: float = 5.0):
        """Start real-time monitoring"""
        if self.is_monitoring:
            logger.warning("Monitoring already started")
            return
            
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(interval_seconds,),
            daemon=True
        )
        self.monitor_thread.start()
        logger.info(f"Started GPU memory monitoring (interval: {interval_seconds}s)")
        
    def stop_monitoring(self):
        """Stop monitoring"""
        self.is_monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5.0)
        logger.info("Stopped GPU memory monitoring")
        
    def _monitoring_loop(self, interval_seconds: float):
        """Main monitoring loop"""
        while self.is_monitoring:
            try:
                # Collect metrics
                memory_metrics = self._collect_memory_metrics()
                processing_metrics = self._collect_processing_metrics()
                
                # Store metrics
                with self.metrics_lock:
                    self.memory_history.append(memory_metrics)
                    self.processing_history.append(processing_metrics)
                    
                    # Keep only last 1000 entries
                    if len(self.memory_history) > 1000:
                        self.memory_history = self.memory_history[-1000:]
                    if len(self.processing_history) > 1000:
                        self.processing_history = self.processing_history[-1000:]
                
                # Check for alerts
                self._check_alerts(memory_metrics, processing_metrics)
                
                # Generate optimization recommendations every 5 minutes
                if (datetime.now() - self.last_optimization_check).total_seconds() > 300:
                    self._generate_recommendations()
                    self.last_optimization_check = datetime.now()
                
                time.sleep(interval_seconds)
                
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                time.sleep(interval_seconds)
                
    def _collect_memory_metrics(self) -> MemoryMetrics:
        """Collect current memory metrics"""
        
        # GPU metrics
        gpu_used_mb = 0
        gpu_total_mb = 0
        gpu_utilization = 0
        
        if TORCH_AVAILABLE and torch.cuda.is_available():
            gpu_used_mb = torch.cuda.memory_allocated() / (1024 * 1024)
            gpu_total_mb = torch.cuda.get_device_properties(0).total_memory / (1024 * 1024)
            gpu_utilization = (gpu_used_mb / gpu_total_mb) * 100 if gpu_total_mb > 0 else 0
            
        # System metrics
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        # Determine memory pressure
        memory_pressure = "low"
        if gpu_utilization > self.alert_thresholds["gpu_memory_critical"] * 100:
            memory_pressure = "critical"
        elif gpu_utilization > self.alert_thresholds["gpu_memory_high"] * 100:
            memory_pressure = "high"
        elif memory.percent > self.alert_thresholds["system_ram_high"] * 100:
            memory_pressure = "medium"
            
        return MemoryMetrics(
            timestamp=datetime.now(),
            gpu_used_mb=gpu_used_mb,
            gpu_total_mb=gpu_total_mb,
            gpu_utilization_percent=gpu_utilization,
            system_ram_used_gb=memory.used / (1024**3),
            system_ram_total_gb=memory.total / (1024**3),
            cpu_percent=cpu_percent,
            active_processes=len([p for p in psutil.process_iter(['pid', 'name']) if 'python' in p.info['name']]),
            memory_pressure=memory_pressure
        )
        
    def _collect_processing_metrics(self) -> ProcessingMetrics:
        """Collect image processing performance metrics"""
        # This would integrate with your actual processing system
        # For now, return mock data
        
        return ProcessingMetrics(
            timestamp=datetime.now(),
            images_processed=42,
            avg_processing_time=15.5,
            memory_per_image_mb=75.2,
            success_rate=0.95,
            current_batch_size=5,
            queue_depth=12
        )
        
    def _check_alerts(self, memory_metrics: MemoryMetrics, processing_metrics: ProcessingMetrics):
        """Check for alert conditions and log warnings"""
        alerts = []
        
        # GPU memory alerts
        if memory_metrics.gpu_utilization_percent > self.alert_thresholds["gpu_memory_critical"] * 100:
            alerts.append(f"CRITICAL: GPU memory usage at {memory_metrics.gpu_utilization_percent:.1f}%")
        elif memory_metrics.gpu_utilization_percent > self.alert_thresholds["gpu_memory_high"] * 100:
            alerts.append(f"WARNING: GPU memory usage at {memory_metrics.gpu_utilization_percent:.1f}%")
            
        # System resource alerts
        if memory_metrics.system_ram_used_gb / memory_metrics.system_ram_total_gb > self.alert_thresholds["system_ram_high"]:
            alerts.append(f"WARNING: System RAM usage high at {memory_metrics.system_ram_used_gb:.1f}GB")
            
        if memory_metrics.cpu_percent > self.alert_thresholds["cpu_high"] * 100:
            alerts.append(f"WARNING: CPU usage high at {memory_metrics.cpu_percent:.1f}%")
            
        # Processing performance alerts
        if processing_metrics.avg_processing_time > self.alert_thresholds["processing_slow"]:
            alerts.append(f"WARNING: Slow processing time {processing_metrics.avg_processing_time:.1f}s per image")
            
        if processing_metrics.queue_depth > self.alert_thresholds["queue_backlog"]:
            alerts.append(f"WARNING: Queue backlog of {processing_metrics.queue_depth} items")
            
        # Log alerts
        for alert in alerts:
            logger.warning(alert)
            
        return alerts
        
    def _generate_recommendations(self):
        """Generate optimization recommendations based on current metrics"""
        if not self.memory_history or not self.processing_history:
            return
            
        recent_memory = self.memory_history[-10:]  # Last 10 measurements
        recent_processing = self.processing_history[-10:]
        
        recommendations = []
        
        # Memory usage recommendations
        avg_gpu_usage = sum(m.gpu_utilization_percent for m in recent_memory) / len(recent_memory)
        
        if avg_gpu_usage > 80:
            recommendations.append({
                "type": "memory",
                "priority": "high",
                "recommendation": "Reduce batch size to 3-4 images to prevent GPU memory overflow",
                "action": "adjust_batch_size",
                "value": 3
            })
        elif avg_gpu_usage < 40:
            recommendations.append({
                "type": "performance", 
                "priority": "medium",
                "recommendation": "Increase batch size to 7-8 images to improve throughput",
                "action": "adjust_batch_size",
                "value": 7
            })
            
        # Processing speed recommendations
        avg_processing_time = sum(p.avg_processing_time for p in recent_processing) / len(recent_processing)
        
        if avg_processing_time > 25:
            recommendations.append({
                "type": "performance",
                "priority": "high",
                "recommendation": "Processing is slow - consider using lower base resolution (512x512)",
                "action": "adjust_base_resolution",
                "value": 512
            })
            
        # Queue management recommendations
        avg_queue_depth = sum(p.queue_depth for p in recent_processing) / len(recent_processing)
        
        if avg_queue_depth > 30:
            recommendations.append({
                "type": "queue",
                "priority": "medium",
                "recommendation": f"High queue depth ({avg_queue_depth:.0f}) - consider adding more GPU workers",
                "action": "add_workers",
                "value": 2
            })
            
        self.recommendations = recommendations
        
    def get_current_metrics(self) -> Dict:
        """Get current system metrics"""
        with self.metrics_lock:
            if not self.memory_history:
                return {"error": "No metrics available"}
                
            latest_memory = self.memory_history[-1]
            latest_processing = self.processing_history[-1] if self.processing_history else None
            
            return {
                "timestamp": latest_memory.timestamp.isoformat(),
                "gpu_memory": {
                    "used_mb": latest_memory.gpu_used_mb,
                    "total_mb": latest_memory.gpu_total_mb,
                    "utilization_percent": latest_memory.gpu_utilization_percent,
                    "pressure": latest_memory.memory_pressure
                },
                "system_resources": {
                    "ram_used_gb": latest_memory.system_ram_used_gb,
                    "ram_total_gb": latest_memory.system_ram_total_gb,
                    "cpu_percent": latest_memory.cpu_percent,
                    "active_processes": latest_memory.active_processes
                },
                "processing": asdict(latest_processing) if latest_processing else {},
                "recommendations": self.recommendations[:3]  # Top 3 recommendations
            }
            
    def get_metrics_history(self, hours: int = 1) -> Dict:
        """Get metrics history for specified time period"""
        with self.metrics_lock:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            memory_data = [
                asdict(m) for m in self.memory_history
                if m.timestamp > cutoff_time
            ]
            
            processing_data = [
                asdict(p) for p in self.processing_history
                if p.timestamp > cutoff_time
            ]
            
            return {
                "time_range_hours": hours,
                "memory_metrics": memory_data,
                "processing_metrics": processing_data,
                "data_points": len(memory_data)
            }
            
    def save_metrics_log(self, filename: str = None) -> str:
        """Save metrics to log file"""
        if filename is None:
            filename = f"gpu_metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
        log_file = self.log_dir / filename
        
        metrics_data = {
            "export_timestamp": datetime.now().isoformat(),
            "memory_history": [asdict(m) for m in self.memory_history],
            "processing_history": [asdict(p) for p in self.processing_history],
            "recommendations": self.recommendations,
            "alert_thresholds": self.alert_thresholds
        }
        
        with open(log_file, 'w') as f:
            json.dump(metrics_data, f, indent=2, default=str)
            
        logger.info(f"Saved metrics log to {log_file}")
        return str(log_file)
        
    def get_optimization_report(self) -> Dict:
        """Get comprehensive optimization report"""
        if not self.memory_history:
            return {"error": "Insufficient data for report"}
            
        # Analyze memory usage patterns
        memory_data = self.memory_history[-100:]  # Last 100 measurements
        
        avg_gpu_usage = sum(m.gpu_utilization_percent for m in memory_data) / len(memory_data)
        max_gpu_usage = max(m.gpu_utilization_percent for m in memory_data)
        min_gpu_usage = min(m.gpu_utilization_percent for m in memory_data)
        
        # Memory pressure analysis
        pressure_counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
        for m in memory_data:
            pressure_counts[m.memory_pressure] += 1
            
        return {
            "analysis_period": f"{len(memory_data)} measurements",
            "gpu_memory_usage": {
                "average_percent": avg_gpu_usage,
                "peak_percent": max_gpu_usage,
                "minimum_percent": min_gpu_usage,
                "pressure_distribution": pressure_counts
            },
            "recommendations": self.recommendations,
            "optimization_opportunities": [
                {
                    "area": "memory_management",
                    "current_state": f"{avg_gpu_usage:.1f}% average GPU usage",
                    "opportunity": "Fine-tune batch sizes based on memory patterns"
                },
                {
                    "area": "performance",
                    "current_state": "Processing large images (4500x5400+)",
                    "opportunity": "Consider progressive upscaling for memory efficiency"
                }
            ]
        }

# Real-time dashboard display
class MemoryDashboard:
    """Simple text-based dashboard for memory monitoring"""
    
    def __init__(self, monitor: GPUMemoryMonitor):
        self.monitor = monitor
        
    def display_current_status(self):
        """Display current memory status"""
        metrics = self.monitor.get_current_metrics()
        
        if "error" in metrics:
            print(f"Error: {metrics['error']}")
            return
            
        print("\n" + "="*60)
        print("GPU MEMORY MONITORING DASHBOARD")
        print("="*60)
        
        # GPU Memory
        gpu = metrics["gpu_memory"]
        print(f"GPU Memory: {gpu['used_mb']:.1f}MB / {gpu['total_mb']:.1f}MB ({gpu['utilization_percent']:.1f}%)")
        print(f"Memory Pressure: {gpu['pressure'].upper()}")
        
        # System Resources
        system = metrics["system_resources"]
        print(f"System RAM: {system['ram_used_gb']:.1f}GB / {system['ram_total_gb']:.1f}GB")
        print(f"CPU Usage: {system['cpu_percent']:.1f}%")
        print(f"Active Processes: {system['active_processes']}")
        
        # Processing Stats
        if metrics["processing"]:
            proc = metrics["processing"]
            print(f"Images Processed: {proc['images_processed']}")
            print(f"Avg Processing Time: {proc['avg_processing_time']:.1f}s")
            print(f"Success Rate: {proc['success_rate']*100:.1f}%")
            print(f"Queue Depth: {proc['queue_depth']}")
        
        # Recommendations
        if metrics["recommendations"]:
            print("\nRECOMMENDATIONS:")
            for rec in metrics["recommendations"]:
                print(f"• [{rec['priority'].upper()}] {rec['recommendation']}")
                
        print("="*60)
        
    def display_optimization_report(self):
        """Display optimization report"""
        report = self.monitor.get_optimization_report()
        
        if "error" in report:
            print(f"Error: {report['error']}")
            return
            
        print("\n" + "="*60)
        print("OPTIMIZATION REPORT")
        print("="*60)
        
        gpu_data = report["gpu_memory_usage"]
        print(f"Analysis Period: {report['analysis_period']}")
        print(f"Average GPU Usage: {gpu_data['average_percent']:.1f}%")
        print(f"Peak GPU Usage: {gpu_data['peak_percent']:.1f}%")
        print(f"Minimum GPU Usage: {gpu_data['minimum_percent']:.1f}%")
        
        print("\nMemory Pressure Distribution:")
        for pressure, count in gpu_data["pressure_distribution"].items():
            percentage = (count / sum(gpu_data["pressure_distribution"].values())) * 100
            print(f"  {pressure.upper()}: {count} ({percentage:.1f}%)")
            
        if report["recommendations"]:
            print("\nCurrent Recommendations:")
            for rec in report["recommendations"]:
                print(f"• [{rec['priority'].upper()}] {rec['recommendation']}")
                
        print("="*60)

# Example usage
async def run_memory_monitoring_demo():
    """Demonstrate memory monitoring"""
    
    # Create monitor
    monitor = GPUMemoryMonitor()
    dashboard = MemoryDashboard(monitor)
    
    # Start monitoring
    monitor.start_monitoring(interval_seconds=3)
    
    print("Starting GPU memory monitoring demo...")
    print("This will monitor for 30 seconds and display status updates")
    
    # Display status updates
    for i in range(10):
        dashboard.display_current_status()
        
        if i == 5:
            print("\nGenerating optimization report...")
            dashboard.display_optimization_report()
            
        await asyncio.sleep(3)
    
    # Stop monitoring and save log
    monitor.stop_monitoring()
    log_file = monitor.save_metrics_log()
    
    print(f"\nMonitoring completed. Log saved to: {log_file}")
    print("Use this data to optimize your GPU memory settings!")

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run demo
    asyncio.run(run_memory_monitoring_demo())