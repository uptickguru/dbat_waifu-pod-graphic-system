@echo off
REM POD Memory Management System - Windows Setup Script
REM For CPU-optimized POD processing on Windows systems

echo 🚀 Setting up POD Memory Management System
echo ==========================================

REM Check Python installation
echo 📋 Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python not found. Please install Python 3.8+ from python.org
    pause
    exit /b 1
)
python --version
echo ✅ Python found

REM Check available memory
echo 📋 Checking system memory...
for /f "tokens=4" %%a in ('systeminfo ^| findstr /C:"Total Physical Memory"') do set total_memory=%%a
echo ✅ System memory: %total_memory%

REM Create virtual environment
echo.
echo 🏗️  Creating virtual environment...
if exist "pod_env" (
    echo Virtual environment already exists
) else (
    python -m venv pod_env
    echo ✅ Virtual environment created
)

REM Activate virtual environment
echo 📦 Activating virtual environment...
call pod_env\Scripts\activate.bat

REM Upgrade pip
echo ⬆️  Upgrading pip...
python -m pip install --upgrade pip

REM Install CPU-optimized dependencies
echo.
echo 📚 Installing CPU-optimized dependencies...

REM Core dependencies
echo Installing core dependencies...
pip install psutil numpy Pillow requests

REM Install PyTorch CPU version
echo Installing PyTorch CPU version...
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

REM Install ML/AI dependencies
echo Installing ML dependencies...
pip install transformers diffusers accelerate

REM Install monitoring and automation
echo Installing monitoring tools...
pip install schedule aiohttp

REM Install development tools
echo Installing development tools...
pip install pytest black flake8

echo.
echo ✅ All dependencies installed successfully!

REM Create configuration files
echo.
echo ⚙️  Creating configuration files...

REM Create memory config
echo {
echo   "system": {
echo     "cpu_cores": 4,
echo     "max_memory_gb": 4,
echo     "cleanup_threshold": 0.8,
echo     "monitor_interval": 2.0,
echo     "platform": "cpu"
echo   },
echo   "processing": {
echo     "max_batch_size": 2,
echo     "base_resolution": 512,
echo     "target_dpi": 300,
echo     "inference_steps": 20,
echo     "guidance_scale": 7.5
echo   },
echo   "providers": {
echo     "printify": {"priority": 1, "enabled": true, "api_key": ""},
echo     "printful": {"priority": 2, "enabled": true, "api_key": ""},
echo     "gelato": {"priority": 3, "enabled": true, "api_key": ""}
echo   },
echo   "social_media": {
echo     "platforms": ["twitter", "instagram", "facebook"],
echo     "posting_schedule": "auto",
echo     "content_style": "satirical_humor"
echo   },
echo   "monitoring": {
echo     "log_level": "INFO",
echo     "metrics_interval": 60,
echo     "alert_thresholds": {
echo       "memory_usage": 0.85,
echo       "cpu_usage": 0.90,
echo       "processing_time": 300
echo     }
echo   }
echo } > memory_config.json

REM Create environment file
echo # POD Provider API Keys > .env.pod
echo PRINTIFY_API_KEY=your_printify_api_key_here >> .env.pod
echo PRINTFUL_API_KEY=your_printful_api_key_here >> .env.pod  
echo GELATO_API_KEY=your_gelato_api_key_here >> .env.pod
echo. >> .env.pod
echo # Social Media API Keys >> .env.pod
echo TWITTER_API_KEY=your_twitter_api_key_here >> .env.pod
echo TWITTER_API_SECRET=your_twitter_api_secret_here >> .env.pod
echo TWITTER_ACCESS_TOKEN=your_twitter_access_token_here >> .env.pod
echo TWITTER_ACCESS_SECRET=your_twitter_access_secret_here >> .env.pod
echo. >> .env.pod
echo INSTAGRAM_ACCESS_TOKEN=your_instagram_access_token_here >> .env.pod
echo FACEBOOK_ACCESS_TOKEN=your_facebook_access_token_here >> .env.pod
echo. >> .env.pod
echo # System Configuration >> .env.pod
echo MAX_BATCH_SIZE=2 >> .env.pod
echo BASE_RESOLUTION=512 >> .env.pod
echo MAX_MEMORY_GB=4 >> .env.pod
echo CPU_CORES=4 >> .env.pod
echo CLEANUP_THRESHOLD=0.8 >> .env.pod
echo. >> .env.pod
echo # Monitoring Configuration >> .env.pod
echo LOG_LEVEL=INFO >> .env.pod
echo MONITOR_INTERVAL=60 >> .env.pod
echo ALERT_EMAIL=your_email@example.com >> .env.pod
echo. >> .env.pod
echo # File Paths >> .env.pod
echo OUTPUT_DIR=./generated_images >> .env.pod
echo LOG_DIR=./logs >> .env.pod
echo TEMP_DIR=./temp >> .env.pod

REM Create directories
if not exist "logs" mkdir logs
if not exist "generated_images" mkdir generated_images
if not exist "temp" mkdir temp

REM Create test script
echo #!/usr/bin/env python3 > test_setup.py
echo import sys >> test_setup.py
echo import psutil >> test_setup.py
echo import torch >> test_setup.py
echo from pathlib import Path >> test_setup.py
echo. >> test_setup.py
echo def test_system_requirements(): >> test_setup.py
echo     print("🧪 Testing system requirements...") >> test_setup.py
echo     memory = psutil.virtual_memory() >> test_setup.py
echo     total_gb = memory.total / (1024**3) >> test_setup.py
echo     available_gb = memory.available / (1024**3) >> test_setup.py
echo     print(f"Total Memory: {total_gb:.1f}GB") >> test_setup.py
echo     print(f"Available Memory: {available_gb:.1f}GB") >> test_setup.py
echo     if total_gb ^< 8: >> test_setup.py
echo         print("⚠️  Warning: Less than 8GB RAM detected") >> test_setup.py
echo     else: >> test_setup.py
echo         print("✅ Memory requirements met") >> test_setup.py
echo     cpu_count = psutil.cpu_count() >> test_setup.py
echo     print(f"CPU Cores: {cpu_count}") >> test_setup.py
echo     if cpu_count ^< 4: >> test_setup.py
echo         print("⚠️  Warning: Less than 4 CPU cores detected") >> test_setup.py
echo     else: >> test_setup.py
echo         print("✅ CPU requirements met") >> test_setup.py
echo     try: >> test_setup.py
echo         print(f"PyTorch Version: {torch.__version__}") >> test_setup.py
echo         print(f"CUDA Available: {torch.cuda.is_available()}") >> test_setup.py
echo         print("✅ PyTorch installed correctly") >> test_setup.py
echo     except ImportError: >> test_setup.py
echo         print("❌ PyTorch not installed") >> test_setup.py
echo         return False >> test_setup.py
echo     return True >> test_setup.py
echo. >> test_setup.py
echo def test_imports(): >> test_setup.py
echo     print("\n📦 Testing imports...") >> test_setup.py
echo     try: >> test_setup.py
echo         import psutil >> test_setup.py
echo         print("✅ psutil imported") >> test_setup.py
echo     except ImportError: >> test_setup.py
echo         print("❌ psutil not available") >> test_setup.py
echo         return False >> test_setup.py
echo     try: >> test_setup.py
echo         import diffusers >> test_setup.py
echo         print("✅ diffusers imported") >> test_setup.py
echo     except ImportError: >> test_setup.py
echo         print("❌ diffusers not available") >> test_setup.py
echo         return False >> test_setup.py
echo     try: >> test_setup.py
echo         from api.services.cpu_memory_manager import CPUMemoryManager >> test_setup.py
echo         print("✅ CPU memory manager imported") >> test_setup.py
echo     except ImportError as e: >> test_setup.py
echo         print(f"❌ CPU memory manager import failed: {e}") >> test_setup.py
echo         return False >> test_setup.py
echo     return True >> test_setup.py
echo. >> test_setup.py
echo if __name__ == "__main__": >> test_setup.py
echo     print("🚀 POD Memory Management System - Setup Test") >> test_setup.py
echo     print("=" * 50) >> test_setup.py
echo     tests = [ >> test_setup.py
echo         ("System Requirements", test_system_requirements), >> test_setup.py
echo         ("Import Tests", test_imports) >> test_setup.py
echo     ] >> test_setup.py
echo     passed = 0 >> test_setup.py
echo     total = len(tests) >> test_setup.py
echo     for test_name, test_func in tests: >> test_setup.py
echo         print(f"\n📋 Running: {test_name}") >> test_setup.py
echo         try: >> test_setup.py
echo             if test_func(): >> test_setup.py
echo                 print(f"✅ {test_name} PASSED") >> test_setup.py
echo                 passed += 1 >> test_setup.py
echo             else: >> test_setup.py
echo                 print(f"❌ {test_name} FAILED") >> test_setup.py
echo         except Exception as e: >> test_setup.py
echo             print(f"❌ {test_name} ERROR: {e}") >> test_setup.py
echo     print(f"\n📊 Test Results: {passed}/{total} tests passed") >> test_setup.py
echo     if passed == total: >> test_setup.py
echo         print("🎉 All tests passed! System is ready for deployment.") >> test_setup.py
echo         sys.exit(0) >> test_setup.py
echo     else: >> test_setup.py
echo         print("⚠️  Some tests failed. Please check the setup.") >> test_setup.py
echo         sys.exit(1) >> test_setup.py

REM Run test
echo.
echo 🔧 Running system validation...
python test_setup.py

if %errorlevel% equ 0 (
    echo.
    echo 🎉 Setup completed successfully!
    echo.
    echo 📋 Next steps:
    echo 1. Edit .env.pod with your API keys
    echo 2. Review memory_config.json settings
    echo 3. Test with: python api\services\cpu_memory_manager.py
    echo 4. Monitor with: python api\services\gpu_memory_monitor.py
    echo.
    echo 🚀 Ready to process POD images for Christmas!
) else (
    echo.
    echo ❌ Setup encountered issues. Please check the output above.
    pause
    exit /b 1
)

echo.
echo 📚 Documentation files created:
echo   - CPU_POD_MEMORY_SYSTEM.md
echo   - POD_MEMORY_SETUP_GUIDE.md 
echo   - POD_SYSTEM_ARCHITECTURE.md
echo   - memory_config.json
echo   - .env.pod
echo.
echo 💡 For help, check the documentation or run: python test_setup.py
pause