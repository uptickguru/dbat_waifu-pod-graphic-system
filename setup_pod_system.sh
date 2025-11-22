#!/bin/bash
# POD Memory Management System - Setup Script
# For CPU-optimized POD processing on systems without GPU

echo "🚀 Setting up POD Memory Management System"
echo "=========================================="

# Check system requirements
echo "📋 Checking system requirements..."

# Check Python version
python_version=$(python3 --version 2>/dev/null || python --version 2>/dev/null)
if [ $? -eq 0 ]; then
    echo "✅ Python found: $python_version"
else
    echo "❌ Python not found. Please install Python 3.8+"
    exit 1
fi

# Check available memory
total_memory=$(free -g | awk '/^Mem:/{print $2}')
if [ "$total_memory" -ge 8 ]; then
    echo "✅ Memory: ${total_memory}GB (Recommended: 8GB+)"
else
    echo "⚠️  Memory: ${total_memory}GB (Minimum: 8GB recommended)"
fi

# Check CPU cores
cpu_cores=$(nproc)
echo "✅ CPU Cores: $cpu_cores"

# Create virtual environment
echo ""
echo "🏗️  Creating virtual environment..."
if [ -d "pod_env" ]; then
    echo "Virtual environment already exists"
else
    python3 -m venv pod_env
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source pod_env/bin/activate 2>/dev/null || source pod_env/Scripts/activate 2>/dev/null

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install CPU-optimized dependencies
echo ""
echo "📚 Installing CPU-optimized dependencies..."

# Core dependencies
echo "Installing core dependencies..."
pip install psutil numpy Pillow requests

# Install PyTorch CPU version
echo "Installing PyTorch CPU version..."
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Install ML/AI dependencies
echo "Installing ML dependencies..."
pip install transformers diffusers accelerate

# Install monitoring and automation
echo "Installing monitoring tools..."
pip install schedule aiohttp

# Install development tools
echo "Installing development tools..."
pip install pytest black flake8

echo ""
echo "✅ All dependencies installed successfully!"

# Create configuration files
echo ""
echo "⚙️  Creating configuration files..."

# Create memory config
cat > memory_config.json << 'EOF'
{
  "system": {
    "cpu_cores": 4,
    "max_memory_gb": 4,
    "cleanup_threshold": 0.8,
    "monitor_interval": 2.0,
    "platform": "cpu"
  },
  "processing": {
    "max_batch_size": 2,
    "base_resolution": 512,
    "target_dpi": 300,
    "inference_steps": 20,
    "guidance_scale": 7.5
  },
  "providers": {
    "printify": {"priority": 1, "enabled": true, "api_key": ""},
    "printful": {"priority": 2, "enabled": true, "api_key": ""},
    "gelato": {"priority": 3, "enabled": true, "api_key": ""}
  },
  "social_media": {
    "platforms": ["twitter", "instagram", "facebook"],
    "posting_schedule": "auto",
    "content_style": "satirical_humor"
  },
  "monitoring": {
    "log_level": "INFO",
    "metrics_interval": 60,
    "alert_thresholds": {
      "memory_usage": 0.85,
      "cpu_usage": 0.90,
      "processing_time": 300
    }
  }
}
EOF

# Create environment file
cat > .env.pod << 'EOF'
# POD Provider API Keys
PRINTIFY_API_KEY=your_printify_api_key_here
PRINTFUL_API_KEY=your_printful_api_key_here  
GELATO_API_KEY=your_gelato_api_key_here

# Social Media API Keys
TWITTER_API_KEY=your_twitter_api_key_here
TWITTER_API_SECRET=your_twitter_api_secret_here
TWITTER_ACCESS_TOKEN=your_twitter_access_token_here
TWITTER_ACCESS_SECRET=your_twitter_access_secret_here

INSTAGRAM_ACCESS_TOKEN=your_instagram_access_token_here
FACEBOOK_ACCESS_TOKEN=your_facebook_access_token_here

# System Configuration
MAX_BATCH_SIZE=2
BASE_RESOLUTION=512
MAX_MEMORY_GB=4
CPU_CORES=4
CLEANUP_THRESHOLD=0.8

# Monitoring Configuration
LOG_LEVEL=INFO
MONITOR_INTERVAL=60
ALERT_EMAIL=your_email@example.com

# File Paths
OUTPUT_DIR=./generated_images
LOG_DIR=./logs
TEMP_DIR=./temp
EOF

# Create systemd service file
cat > pod-processor.service << 'EOF'
[Unit]
Description=POD Memory Management System
After=network.target
Documentation=https://github.com/your-repo/waifu-pod-system

[Service]
Type=simple
User=%i
WorkingDirectory=/home/%i/waifu
Environment=PATH=/home/%i/waifu/pod_env/bin
ExecStart=/home/%i/waifu/pod_env/bin/python api/services/cpu_memory_manager.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

# Memory and CPU limits
MemoryMax=6G
CPUQuota=80%

# Security
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only

[Install]
WantedBy=multi-user.target
EOF

# Create logs directory
mkdir -p logs generated_images temp

# Create test script
cat > test_setup.py << 'EOF'
#!/usr/bin/env python3
"""Test script to validate POD memory management setup"""

import sys
import psutil
import torch
from pathlib import Path

def test_system_requirements():
    """Test system meets requirements"""
    print("🧪 Testing system requirements...")
    
    # Test memory
    memory = psutil.virtual_memory()
    total_gb = memory.total / (1024**3)
    available_gb = memory.available / (1024**3)
    
    print(f"Total Memory: {total_gb:.1f}GB")
    print(f"Available Memory: {available_gb:.1f}GB")
    
    if total_gb < 8:
        print("⚠️  Warning: Less than 8GB RAM detected")
    else:
        print("✅ Memory requirements met")
    
    # Test CPU
    cpu_count = psutil.cpu_count()
    print(f"CPU Cores: {cpu_count}")
    
    if cpu_count < 4:
        print("⚠️  Warning: Less than 4 CPU cores detected")
    else:
        print("✅ CPU requirements met")
    
    # Test PyTorch
    try:
        print(f"PyTorch Version: {torch.__version__}")
        print(f"CUDA Available: {torch.cuda.is_available()}")
        print("✅ PyTorch installed correctly")
    except ImportError:
        print("❌ PyTorch not installed")
        return False
    
    return True

def test_imports():
    """Test all required imports"""
    print("\n📦 Testing imports...")
    
    try:
        import psutil
        print("✅ psutil imported")
    except ImportError:
        print("❌ psutil not available")
        return False
    
    try:
        import diffusers
        print("✅ diffusers imported")
    except ImportError:
        print("❌ diffusers not available")
        return False
    
    try:
        from api.services.cpu_memory_manager import CPUMemoryManager
        print("✅ CPU memory manager imported")
    except ImportError as e:
        print(f"❌ CPU memory manager import failed: {e}")
        return False
    
    return True

def test_memory_calculations():
    """Test memory calculations"""
    print("\n🧠 Testing memory calculations...")
    
    # Test 4500x5400 image calculation
    width, height = 4500, 5400
    base_memory = (width * height * 4 * 4) / (1024 * 1024)  # 4 channels, 4 bytes per float
    processing_overhead = base_memory * 0.15
    model_memory = 800  # CPU model
    total_memory = base_memory + processing_overhead + model_memory
    
    print(f"4500×5400 image memory: {total_memory:.1f}MB")
    
    if total_memory < 2000:
        print("✅ Memory calculation reasonable")
    else:
        print("⚠️  High memory usage detected")
    
    return True

if __name__ == "__main__":
    print("🚀 POD Memory Management System - Setup Test")
    print("=" * 50)
    
    tests = [
        ("System Requirements", test_system_requirements),
        ("Import Tests", test_imports),
        ("Memory Calculations", test_memory_calculations)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Running: {test_name}")
        try:
            if test_func():
                print(f"✅ {test_name} PASSED")
                passed += 1
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"❌ {test_name} ERROR: {e}")
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready for deployment.")
        sys.exit(0)
    else:
        print("⚠️  Some tests failed. Please check the setup.")
        sys.exit(1)
EOF

# Make test script executable
chmod +x test_setup.py

echo ""
echo "🔧 Running system validation..."
python test_setup.py

if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 Setup completed successfully!"
    echo ""
    echo "📋 Next steps:"
    echo "1. Edit .env.pod with your API keys"
    echo "2. Review memory_config.json settings"
    echo "3. Test with: python api/services/cpu_memory_manager.py"
    echo "4. Monitor with: python api/services/gpu_memory_monitor.py"
    echo ""
    echo "🚀 Ready to process POD images for Christmas!"
else
    echo ""
    echo "❌ Setup encountered issues. Please check the output above."
    exit 1
fi

echo ""
echo "📚 Documentation files created:"
echo "  - CPU_POD_MEMORY_SYSTEM.md"
echo "  - POD_MEMORY_SETUP_GUIDE.md" 
echo "  - POD_SYSTEM_ARCHITECTURE.md"
echo "  - memory_config.json"
echo "  - .env.pod"
echo ""
echo "💡 For help, check the documentation or run: python test_setup.py"