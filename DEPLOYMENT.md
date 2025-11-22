# 🚀 Waifu Empire Deployment Guide

## Quick Start Options

### Option 1: Docker Compose (Recommended for Production)
```bash
# Make deploy script executable
chmod +x deploy.sh

# Deploy everything
./deploy.sh
```

### Option 2: Manual Docker Build
```bash
# Build and run main application
docker build -t waifu-empire .
docker run -d -p 3001:3001 --name waifu-app waifu-empire

# Run with full stack
docker-compose up -d
```

### Option 3: Development Mode (Tonight's Setup)
```bash
# Frontend development server
npm run dev

# Backend API server (in separate terminal)
node api/server.js

# Python services (for image processing)
python api/services/gpu_scheduler.py
python api/services/image_grader.py
```

## 🏗️ Architecture Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Nginx Proxy   │    │   Admin Dashboard│    │   n8n Workflows │
│   (Port 80/443) │    │   (Port 3001)   │    │   (Port 5678)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Backend API   │
                    │   (Node.js)     │
                    └─────────────────┘
                                 │
                    ┌─────────────────┐
                    │   PostgreSQL    │
                    │   (Database)    │
                    └─────────────────┘
                                 │
                    ┌─────────────────┐
                    │   Python        │
                    │   Services      │
                    │   (AI/ML)       │
                    └─────────────────┘
```

## 🖥️ Deployment Options

### Tonight's Immediate Setup (CPU Only)
For tonight's testing, you can run everything directly on your machine:

1. **Admin Dashboard**: Already running ✅
2. **Image Generation**: CPU-based with your existing SD setup
3. **GPU Monitoring**: Ready for when you add GPU containers
4. **n8n Workflows**: Can be added via Docker

### Docker Containers for CPU Image Generation

The system includes:
- **waifu-app**: Main Node.js application
- **image-processor**: Python services for CPU image generation
- **redis**: Caching and session management
- **postgres**: Production database
- **nats**: Message queuing for distributed processing
- **n8n**: Visual workflow automation
- **nginx**: Reverse proxy and load balancing

### GPU Support
When you're ready to add your RTX 2060/A5000:
- **gpu-monitor**: GPU monitoring service with CUDA support
- **image-processor-gpu**: GPU-accelerated image generation

## 🚀 Deployment Commands

### Start Everything
```bash
docker-compose up -d
```

### Scale Services
```bash
# Add more image processors
docker-compose up -d --scale image-processor=3

# Add GPU workers
docker-compose up -d --scale gpu-monitor=2
```

### Monitor Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f waifu-app
```

### Update Services
```bash
# Pull latest images
docker-compose pull

# Restart with new images
docker-compose up -d
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root:
```env
# Database
DATABASE_URL=postgresql://waifu_admin:your_password@postgres:5432/waifu_empire

# Redis
REDIS_URL=redis://redis:6379

# NATS
NATS_URL=nats://nats:4222

# API Keys (add your actual keys)
OPENAI_API_KEY=your_openai_key
STABILITY_API_KEY=your_stability_key
ONLYFANS_API_KEY=your_onlyfans_key

# Blockchain
ETHEREUM_RPC_URL=https://mainnet.infura.io/v3/your_project_id
POLYGON_RPC_URL=https://polygon-rpc.com

# Security
JWT_SECRET=your_super_secret_jwt_key
ENCRYPTION_KEY=your_32_character_encryption_key
```

### GPU Configuration
For GPU support, ensure you have:
- NVIDIA Docker runtime installed
- CUDA drivers on host machine
- Sufficient VRAM (6GB+ recommended)

## 📊 Monitoring

### Health Checks
- Application: `http://localhost/health`
- API Status: `http://localhost/api/admin/system-status`
- GPU Status: Check admin dashboard GPU tab

### Metrics
- Prometheus metrics: `http://localhost:9090`
- Grafana dashboards: `http://localhost:3000`

## 🔄 Continuous Deployment

### GitHub Actions (Recommended)
Set up automatic deployment on push to main branch.

### Manual Deployment
```bash
# Pull latest code
git pull origin main

# Rebuild and restart
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## 🛡️ Security

- All API keys encrypted at rest
- HTTPS ready (configure SSL certificates)
- Rate limiting enabled
- Input validation and sanitization
- Non-root container users

## 📈 Scaling

### Horizontal Scaling
```bash
# Add more app instances
docker-compose up -d --scale waifu-app=3

# Load balance across instances
# Nginx automatically handles this
```

### Vertical Scaling
Adjust resource limits in `docker-compose.yml`:
```yaml
deploy:
  resources:
    limits:
      memory: 8G
      cpus: '4.0'
```

## 🎯 Next Steps

1. **Tonight**: Test the admin dashboard and basic functionality
2. **This Week**: Add your API keys and configure channels
3. **Next Week**: Deploy to your GPU rental machines
4. **Future**: Scale to 40+ channels and video content

## 🆘 Troubleshooting

### Common Issues
```bash
# Check service status
docker-compose ps

# View logs for errors
docker-compose logs [service-name]

# Restart specific service
docker-compose restart [service-name]

# Reset everything
docker-compose down -v
docker-compose up -d
```

### Performance Tuning
- Monitor memory usage: `docker stats`
- Adjust worker processes in services
- Optimize database queries
- Use Redis caching effectively

---

**Ready to deploy your waifu empire! 🎌✨**