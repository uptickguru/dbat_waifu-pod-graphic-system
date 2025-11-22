# Waifu Content Empire - n8n Workflow Setup Guide

## Overview
This guide walks you through setting up the complete waifu content empire automation using n8n visual workflow automation.

## Prerequisites
- n8n instance running (local or cloud)
- Backend API server running on `http://localhost:8000`
- Discord webhook for notifications (optional)
- Platform API credentials (OnlyFans, Fansly, etc.)

## Workflow Components

### 1. Main Pipeline Workflow (`waifu_content_empire_complete.json`)
The complete automated pipeline includes:

#### GPU Monitoring & Job Scheduling
- **Cron Trigger**: Runs every 2 hours to check for idle GPUs
- **GPU Status Check**: Queries available GPU resources
- **Idle GPU Detection**: Routes to content generation or stock image creation
- **Channel Configuration**: Dynamically loads active channels and their settings

#### Image Generation Pipeline
- **Batch Job Preparation**: Creates 25 images per channel with proper prompts
- **Priority Assignment**: Adult channels get high priority, family channels normal
- **Generation Monitoring**: Webhook-based completion tracking
- **Error Handling**: Automatic retry and fallback mechanisms

#### Image Grading & Categorization
- **Batch Grading**: Processes images with your 0.03 adult content threshold
- **Multi-factor Scoring**: Technical quality, adult content, distortion, aesthetic
- **Automatic Categorization**: 
  - Family safe (adult_score ≤ 0.03)
  - Adult content (adult_score > 0.03)
  - NFT candidates (high quality + family safe)
  - Rejected (low overall score)

#### Platform Distribution
- **Family Platforms**: Instagram, Facebook, Etsy, Shutterstock
- **Adult Platforms**: OnlyFans, Fansly, LoyalFans
- **Content Routing**: Automatic based on grading results
- **Metadata Embedding**: Prevents content misrouting

#### Advanced Features
- **LoRA Training**: Uses high-rated images for model improvement
- **Stock Image Generation**: Utilizes idle GPU time for revenue
- **NFT Evaluation**: Identifies high-value candidates
- **Analytics Tracking**: Performance metrics and insights
- **Discord Notifications**: Real-time status updates

### 2. Setup Instructions

#### Step 1: Import Workflow
1. Open n8n interface
2. Click "Import" and select `waifu_content_empire_complete.json`
3. Configure credentials:
   - HTTP Header Auth for API calls
   - Discord webhook URL for notifications

#### Step 2: Configure API Endpoints
Ensure your backend implements these endpoints:

```
GET  /api/gpu/status              - Get available GPUs
GET  /api/channels/active          - Get active channels
POST /api/generation/batch        - Submit generation jobs
GET  /api/images/ungraded          - Get images for grading
POST /api/images/grade            - Grade images (batch)
POST /api/platforms/distribute     - Distribute to platforms
POST /api/nft/evaluate            - Evaluate NFT candidates
POST /api/stock/generate           - Generate stock images
POST /api/lora/train               - Train LoRA models
POST /api/analytics/update         - Update analytics
```

#### Step 3: Channel Configuration
Your channels should include:
```json
{
  "id": "channel_id",
  "name": "Fairy Waifus",
  "type": "family",
  "safety_level": "clean",
  "prompt_template": "beautiful fairy waifu, magical forest background",
  "negative_prompt": "nsfw, nude, adult content",
  "platforms": ["instagram", "facebook", "etsy"]
}
```

#### Step 4: Platform Integration
Configure platform-specific settings:

**Family Platforms:**
- Instagram: Business account with content scheduling
- Facebook: Page integration with automated posting
- Etsy: Product listing automation
- Shutterstock: Stock photo submission

**Adult Platforms:**
- OnlyFans: Content scheduling and PPV setup
- Fansly: Automated posting with tier management
- LoyalFans: Content distribution and fan engagement

### 3. Monitoring & Alerts

#### Discord Notifications
The workflow sends detailed notifications including:
- Batch generation status
- Grading results breakdown
- Platform distribution summary
- GPU utilization metrics
- Error alerts and warnings

#### Analytics Dashboard
Track key metrics:
- Daily image generation count
- Platform performance by channel
- Revenue from stock images
- NFT candidate identification rate
- GPU utilization efficiency

### 4. Advanced Configuration

#### Grading Thresholds
Customize in the "Grade Images Batch" node:
- Adult content threshold: 0.03 (your strict requirement)
- Quality threshold: 0.7 (technical quality)
- Aesthetic threshold: 0.6 (visual appeal)

#### Batch Sizes
Adjust generation volumes:
- Main channels: 25 images per batch
- Stock images: Variable based on idle time
- LoRA training: High-rated images only

#### Scheduling
Modify cron triggers:
- Main pipeline: Every 2 hours (default)
- Stock generation: When GPUs idle
- Platform posting: Platform-specific optimal times

### 5. Troubleshooting

#### Common Issues
1. **GPU Not Detected**: Check GPU monitoring service
2. **Generation Failures**: Verify SDXL engine status
3. **Platform Rejections**: Review content guidelines
4. **Grading Errors**: Check image file integrity

#### Debug Mode
Enable verbose logging:
- Set `DEBUG=true` environment variable
- Check n8n execution logs
- Review API server logs

### 6. Scaling Considerations

#### Multiple GPU Farms
- Deploy NATS across GPU locations
- Configure load balancing
- Set up cross-farm job distribution

#### Channel Expansion
- Add new channels via database
- Update platform integrations
- Modify grading criteria as needed

#### Performance Optimization
- Batch processing for efficiency
- Parallel GPU utilization
- Caching for frequently used prompts

## Next Steps
1. Set up platform API integrations
2. Configure content scheduling
3. Implement user feedback loop
4. Add video generation pipeline
5. Deploy monitoring dashboard

## Support
For issues or questions:
- Check n8n execution logs
- Review API server logs
- Verify platform API credentials
- Test individual workflow components