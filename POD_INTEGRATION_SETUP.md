# POD Integration Setup Guide

This guide walks you through setting up the Print-on-Demand (POD) integration with your existing waifu content empire.

## Overview

The POD system integrates with your existing waifu empire through:
- **NATS messaging** for event-driven communication
- **n8n workflows** for visual automation
- **Microservice architecture** for scalability
- **Top 3 POD providers**: Printify, Printful, and Gelato

## Architecture

```
Waifu Empire (Existing) <-> NATS <-> POD Microservice <-> POD APIs
     |
     v
   n8n Workflows <-> Social Media Automation
```

## Quick Start (Top 3 Providers)

### 1. API Key Configuration

Create a `.env` file in your project root:

```bash
# POD Provider API Keys
PRINTIFY_API_KEY=your_printify_api_key_here
PRINTFUL_API_KEY=your_printful_api_key_here  
GELATO_API_KEY=your_gelato_api_key_here

# POD Service Configuration
POD_SERVICE_PORT=3001
POD_SERVICE_URL=http://localhost:3001
```

### 2. Get Your API Keys

#### Printify (Priority #1)
1. Sign up at [Printify](https://printify.com)
2. Go to Account → API
3. Create new API key
4. Note your Shop ID from the dashboard

#### Printful (Priority #2)  
1. Sign up at [Printful](https://printful.com)
2. Go to Settings → API
3. Generate API key
4. Connect your store

#### Gelato (Priority #3)
1. Sign up at [Gelato](https://gelato.com)
2. Go to Developer → API Keys
3. Create new API key
4. Set up your store

### 3. Start the POD Microservice

```bash
cd waifu/api/services
python pod_integration_service.py
```

### 4. Configure n8n Workflows

1. Import the POD workflow:
   ```bash
   # In n8n interface, import from file
   n8n_workflows/pod_campaign_workflow.json
   ```

2. Configure webhook endpoints to point to your services

3. Activate the workflow

## Integration Points

### NATS Event Flow

1. **Trending Topic Detected** → `pod.campaign.start`
2. **Artwork Generated** → `pod.design.ready` 
3. **Product Uploaded** → `pod.product.published`
4. **Upload Failed** → `pod.product.failed`
5. **Campaign Complete** → `pod.campaign.completed`

### API Endpoints

The POD microservice exposes these endpoints:

- `POST /api/pod/campaign/start` - Start new campaign
- `POST /api/pod/design/ready` - Notify design completion
- `GET /api/pod/products/recent` - Get recent products
- `POST /api/pod/campaign/failed` - Report failures
- `GET /api/pod/analytics/daily` - Get daily analytics

## Product Strategy

### Recommended Products (Start with these)

1. **T-Shirts** (Highest margin, broad appeal)
   - Printify: $8.50 cost → $24.99 retail (65% markup)
   - Printful: $9.25 cost → $26.99 retail
   - Gelato: $7.80 cost → $22.99 retail

2. **Mugs** (Easy gifts, good volume)
   - Printify: $6.50 cost → $16.99 retail
   - Printful: $7.00 cost → $17.99 retail
   - Gelato: $5.90 cost → $15.99 retail

3. **Posters** (Art-focused, low shipping)
   - Printify: $9.00 cost → $19.99 retail
   - Printful: $10.50 cost → $21.99 retail
   - Gelato: $8.50 cost → $18.99 retail

### Satirical Content Strategy

**High-Performing Angles**:
- Tech industry satire (AI, crypto, social media)
- Political humor (balanced, clever)
- Pop culture commentary
- Workplace humor
- Relationship satire

**Content Guidelines**:
- Keep it clever, not offensive
- Use trending hashtags
- Time-sensitive content performs best
- Visual humor works better than text-heavy

## Testing Your Setup

### 1. Manual Campaign Test

```bash
curl -X POST http://localhost:3001/api/pod/campaign/start \
  -H "Content-Type: application/json" \
  -d '{
    "topic_id": "test_001",
    "trending_topic": "AI Coffee Crisis",
    "satirical_angle": "When AI tries to make coffee with USB cables",
    "virality_score": 85,
    "product_types": ["tshirt", "mug"]
  }'
```

### 2. Check Campaign Status

```bash
curl http://localhost:3001/api/pod/campaign/test_001/status
```

### 3. Verify Product Uploads

Check your Printify/Printful/Gelato dashboards for test products.

## Monitoring & Analytics

### Key Metrics to Track

- **Campaign Success Rate**: Successful uploads / Total campaigns
- **Provider Performance**: Which platform performs best
- **Revenue Potential**: Estimated earnings per campaign
- **Social Engagement**: Likes, shares, comments on promoted products

### Daily Reports

The system sends daily Slack/email reports with:
- Total campaigns launched
- Products successfully uploaded
- Revenue potential
- Top-performing providers
- Trending topics analysis

## Troubleshooting

### Common Issues

**"Permission denied for table" error**:
```sql
-- Grant permissions in Supabase
GRANT ALL PRIVILEGES ON published_content TO authenticated;
GRANT SELECT ON published_content TO anon;
```

**API Rate Limiting**:
- Printify: 100 requests/minute
- Printful: 120 requests/minute  
- Gelato: 80 requests/minute

**Product Upload Failures**:
- Check image format (PNG/JPG recommended)
- Verify product variants exist
- Ensure API keys are valid
- Check provider service status

### Support Channels

1. **Provider Support**:
   - Printify: support@printify.com
   - Printful: support@printful.com
   - Gelato: support@gelato.com

2. **System Logs**:
   ```bash
   tail -f logs/pod_service.log
   tail -f logs/nats_bridge.log
   ```

## Scaling Strategy

### Phase 1 (Launch Week)
- Focus on Printify only
- Test with 5-10 trending topics
- Monitor performance closely

### Phase 2 (Week 2-3)
- Add Printful integration
- Scale to 20-30 topics daily
- Implement social media automation

### Phase 3 (Month 2)
- Add Gelato and other providers
- Optimize based on performance data
- Expand product catalog

## Next Steps

1. **Set up API keys** for the 3 providers
2. **Test the integration** with a few manual campaigns
3. **Monitor performance** and adjust pricing
4. **Scale up** based on initial results
5. **Add more providers** as needed

The system is designed to be production-ready by Christmas with the top 3 providers. Start with Printify for fastest deployment, then add Printful and Gelato as you validate the business model.