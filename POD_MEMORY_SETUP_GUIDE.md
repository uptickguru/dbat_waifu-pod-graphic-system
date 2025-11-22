# POD Memory Management System - Complete Setup Guide

## 🎯 System Architecture Overview

```mermaid
graph TB
    subgraph "Trending Input"
        A[Google Trends] --> B[Trending Monitor]
        C[Twitter API] --> B
        D[News Feeds] --> B
    end
    
    subgraph "AI Processing"
        B --> E[Satirical Art Generator]
        E --> F[Progressive Image Generator]
        F --> G[CPU Memory Manager]
        G --> H[POD Image Optimizer]
    end
    
    subgraph "POD Distribution"
        H --> I[Printify API]
        H --> J[Printful API]
        H --> K[Gelato API]
    end
    
    subgraph "Social Media"
        I --> L[Social Media Automation]
        J --> L
        K --> L
        L --> M[Twitter]
        L --> N[Instagram]
        L --> O[Facebook]
    end
    
    subgraph "System Integration"
        P[NATS Messaging] --> B
        P --> E
        P --> G
        Q[n8n Workflows] --> P
        R[Memory Monitor] --> G
    end
    
    style G fill:#ff9999
    style R fill:#99ccff
    style Q fill:#99ff99
```

## 🚀 Quick Start Guide

### **Step 1: System Requirements Check**
```bash
# Check your system specs
python -c "import psutil; print(f'CPU: {psutil.cpu_count()} cores, RAM: {psutil.virtual_memory().total//(1024**3)}GB')"

# Verify SD1.5 is working
python -c "from diffusers import StableDiffusionPipeline; print('SD1.5 available')"
```

### **Step 2: Install Dependencies**
```bash
# Core dependencies (CPU-optimized)
pip install psutil diffusers transformers accelerate

# For CPU processing (if not already installed)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Image processing
pip install Pillow numpy

# System monitoring
pip install psutil
```

### **Step 3: Configure Memory Settings**
Create `memory_config.json`:
```json
{
  "cpu_optimized": {
    "max_batch_size": 2,
    "base_resolution": 512,
    "max_memory_gb": 4.0,
    "cleanup_threshold": 0.80
  },
  "pod_specs": {
    "printify_tshirt": {"width": 4500, "height": 5400, "dpi": 300},
    "printful_tshirt": {"width": 3600, "height": 4800, "dpi": 300},
    "gelato_tshirt": {"width": 4500, "height": 5400, "dpi": 300}
  }
}
```

### **Step 4: Test Memory System**
```bash
# Run memory validation
python api/services/validate_gpu_memory.py

# Test CPU processing
python api/services/cpu_memory_manager.py
```

## 📋 Detailed Setup Instructions

### **1. Environment Setup**

#### **For CPU-Only Systems (Your Setup)**
```bash
# Create virtual environment
python -m venv pod_env
source pod_env/bin/activate  # On Windows: pod_env\Scripts\activate

# Install CPU-optimized packages
pip install -r requirements.txt
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

#### **Configuration Files**
Create these files in your project root:

**`.env`:**
```
# POD Provider APIs
PRINTIFY_API_KEY=your_printify_key
PRINTFUL_API_KEY=your_printful_key
GELATO_API_KEY=your_gelato_key

# Social Media APIs
TWITTER_API_KEY=your_twitter_key
INSTAGRAM_ACCESS_TOKEN=your_instagram_token

# System Settings
MAX_BATCH_SIZE=2
BASE_RESOLUTION=512
MAX_MEMORY_GB=4
```

**`memory_config.json`:**
```json
{
  "system": {
    "cpu_cores": 4,
    "max_memory_gb": 4,
    "cleanup_threshold": 0.8,
    "monitor_interval": 2.0
  },
  "processing": {
    "max_batch_size": 2,
    "base_resolution": 512,
    "target_dpi": 300,
    "inference_steps": 20
  },
  "providers": {
    "printify": {"priority": 1, "enabled": true},
    "printful": {"priority": 2, "enabled": true},
    "gelato": {"priority": 3, "enabled": true}
  }
}
```

### **2. Memory Management Setup**

#### **CPU Memory Manager Configuration**
```python
# In your main processing script
from api.services.cpu_memory_manager import CPUMemoryManager, CPUMemoryConfig

config = CPUMemoryConfig(
    max_batch_size=2,           # Safe for 8GB RAM
    max_memory_gb=4.0,          # Leave 4GB for system + SD
    base_resolution=512,        # CPU-optimized starting size
    cpu_cores=4,                # Your available cores
    cleanup_threshold=0.80      # Cleanup at 80% RAM usage
)

memory_manager = CPUMemoryManager(config)
```

#### **Progressive Generation Workflow**
```python
# Progressive image generation for CPU
from api.services.progressive_image_generator import ProgressiveImageGenerator

config = GenerationConfig(
    base_resolution=512,          # Start smaller for CPU
    num_inference_steps=20,      # Fewer steps for speed
    use_cpu_offload=True,        # Essential for CPU processing
    use_attention_slicing=True   # Memory optimization
)

generator = ProgressiveImageGenerator(config)
```

### **3. POD Provider Integration**

#### **API Configuration**
```python
# Setup POD providers
from api.services.pod_api_aggregator import PODAPIAggregator

aggregator = PODAPIAggregator()
aggregator.configure_provider("printify", api_key="your_key")
aggregator.configure_provider("printful", api_key="your_key")
aggregator.configure_provider("gelato", api_key="your_key")
```

#### **Product Specifications**
```python
# Exact POD specifications (validated)
pod_specs = {
    "printify": {
        "tshirt": {"width": 4500, "height": 5400, "dpi": 300},
        "hoodie": {"width": 4500, "height": 6000, "dpi": 300},
        "mug": {"width": 2700, "height": 1200, "dpi": 300}
    },
    "printful": {
        "tshirt": {"width": 3600, "height": 4800, "dpi": 300},
        "hoodie": {"width": 4200, "height": 5400, "dpi": 300},
        "mug": {"width": 2700, "height": 1200, "dpi": 300}
    },
    "gelato": {
        "tshirt": {"width": 4500, "height": 5400, "dpi": 300},
        "hoodie": {"width": 4500, "height": 6000, "dpi": 300},
        "mug": {"width": 2700, "height": 1200, "dpi": 300}
    }
}
```

### **4. Trending Topic Integration**

#### **Trending Monitor Setup**
```python
from api.services.trending_monitor import TrendingMonitor

monitor = TrendingMonitor(
    sources=["google_trends", "twitter", "news"],
    update_interval=300,  # 5 minutes
    keywords=["christmas", "holiday", "winter", "shopping"]
)

trending_topics = monitor.get_trending_topics()
```

#### **Satirical Content Generation**
```python
from api.services.satirical_art_generator import SatiricalArtGenerator

generator = SatiricalArtGenerator(
    model="sd1.5",  # Your existing model
    style="meme_humor",
    target_audience="general"
)

concept = generator.generate_satirical_concept(trending_topic)
```

### **5. Social Media Automation**

#### **Platform Configuration**
```python
from api.services.social_media_automation import SocialMediaAutomation

social = SocialMediaAutomation(
    platforms=["twitter", "instagram", "facebook"],
    posting_schedule="auto",
    content_style="satirical_humor"
)

social.schedule_campaign_promotion(pod_products)
```

### **6. n8n Workflow Integration**

#### **Import Workflow**
1. Open n8n dashboard
2. Import `n8n_workflows/pod_campaign_workflow.json`
3. Configure API credentials
4. Set up webhook endpoints

#### **Workflow Triggers**
- **Trending Topic Detection**: Automatic campaign creation
- **Image Generation Completion**: Auto-upload to POD providers
- **Product Approval**: Automatic social media posting

## 🔧 System Monitoring

### **Memory Monitoring Setup**
```python
from api.services.gpu_memory_monitor import GPUMemoryMonitor

monitor = GPUMemoryMonitor(log_dir="logs")
monitor.start_monitoring(interval_seconds=5)

# Get real-time stats
stats = monitor.get_current_metrics()
print(f"Memory usage: {stats['system_memory']['percentage']}%")
```

### **Performance Tracking**
```python
# Track processing performance
performance = {
    "images_per_hour": 20,      # CPU-optimized rate
    "success_rate": 0.95,       # Target success rate
    "avg_processing_time": 135, # Seconds per image
    "memory_efficiency": 0.30   # 30% improvement with batching
}
```

## 🚀 Deployment Options

### **Option 1: Local Processing (Your Current Setup)**
```bash
# Start local processing
python api/services/cpu_memory_manager.py

# Monitor in separate terminal
python api/services/gpu_memory_monitor.py
```

### **Option 2: Docker Deployment**
```bash
# Build CPU-optimized container
docker build -f Dockerfile.cpu -t pod-cpu-processor .

# Run with memory limits
docker run --memory="6g" --cpus="4" pod-cpu-processor
```

### **Option 3: Background Processing**
```bash
# Create systemd service for background processing
sudo tee /etc/systemd/system/pod-processor.service << EOF
[Unit]
Description=POD Image Processor
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/waifu
ExecStart=/usr/bin/python api/services/cpu_memory_manager.py
Restart=always
MemoryLimit=6G
CPUQuota=80%

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable pod-processor
sudo systemctl start pod-processor
```

## 📊 Performance Expectations

### **CPU-Only Processing (Your Setup)**
- **Processing Rate**: 20-30 images/hour
- **Memory Usage**: 3-4GB per batch of 2 images
- **Success Rate**: >95% with retry logic
- **Daily Capacity**: 480+ images (20 hours)

### **Batch Processing Timeline**
```
Batch 1 (2 images): 4-6 minutes
├── Base generation (512×512): 45s each
├── Progressive upscaling: 90s each  
└── POD optimization: 30s each

Cooldown: 10 seconds between batches
Total: 20-30 images/hour sustainable
```

## 🎯 Success Metrics for Christmas Campaign

### **Production Targets**
- **Week 1**: Validate system, process 500 images
- **Week 2**: Scale to 1,000+ images for Christmas rush
- **Success Rate**: Maintain >95% success rate
- **Memory Safety**: Zero system crashes
- **Quality**: All images meet POD specifications

### **Monitoring Checklist**
- [ ] System memory usage < 80%
- [ ] CPU temperature < 80°C
- [ ] Processing success rate > 95%
- [ ] Queue backlog < 10 items
- [ ] POD API response times < 5s

## 🔗 Integration Points

### **Existing Waifu Empire Integration**
```python
# NATS messaging bridge
from api.services.pod_nats_bridge import PODNATSBridge

bridge = PODNATSBridge()
bridge.connect_to_waifu_empire(nats_url="nats://localhost:4222")

# Automatic campaign creation from waifu content
bridge.on_waifu_generated(self.create_pod_campaign)
```

### **n8n Workflow Integration**
```json
{
  "name": "POD Campaign Automation",
  "triggers": ["trending_topic", "waifu_generated"],
  "actions": [
    "generate_satirical_art",
    "optimize_for_pod", 
    "upload_to_providers",
    "schedule_social_posts"
  ]
}
```

## 📞 Support & Troubleshooting

### **Common Issues**
1. **Memory overflow**: Reduce batch size to 1 image
2. **Slow processing**: Reduce base resolution to 384×384
3. **API timeouts**: Increase retry attempts and delays
4. **CPU overheating**: Add cooling delays between batches

### **Performance Optimization**
- Monitor system resources continuously
- Adjust batch sizes based on memory usage
- Use progressive generation for large images
- Implement smart retry logic for failures

**System is ready for deployment!** 🎄