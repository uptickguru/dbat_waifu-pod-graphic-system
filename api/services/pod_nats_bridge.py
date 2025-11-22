import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

# Import NATS if available, otherwise create mock implementation
try:
    import nats
    from nats.aio.client import Client as NATSClient
    NATS_AVAILABLE = True
except ImportError:
    NATS_AVAILABLE = False
    logging.warning("NATS not available, using mock implementation")

class PODCampaignStatus(Enum):
    PENDING = "pending"
    DESIGNING = "designing"
    UPLOADING = "uploading"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class PODCampaignEvent:
    """POD Campaign event for NATS messaging"""
    event_id: str
    campaign_id: str
    topic_id: str
    trending_topic: str
    satirical_angle: str
    status: PODCampaignStatus
    timestamp: datetime
    provider_results: Dict[str, str] = None
    error_message: str = None
    metadata: Dict = None

class PODNATSBridge:
    """Bridge between waifu empire and POD microservice via NATS"""
    
    def __init__(self, nats_url: str = "nats://localhost:4222"):
        self.nats_url = nats_url
        self.nc = None
        self.logger = logging.getLogger(__name__)
        
        # NATS subject patterns
        self.subjects = {
            'campaign_start': 'pod.campaign.start',
            'campaign_status': 'pod.campaign.status',
            'design_ready': 'pod.design.ready',
            'product_published': 'pod.product.published',
            'product_failed': 'pod.product.failed',
            'provider_status': 'pod.provider.status',
            'campaign_analytics': 'pod.campaign.analytics'
        }
        
        # Event handlers
        self.handlers = {
            self.subjects['campaign_start']: self._handle_campaign_start,
            self.subjects['design_ready']: self._handle_design_ready,
            self.subjects['product_published']: self._handle_product_published,
            self.subjects['product_failed']: self._handle_product_failed
        }

    async def initialize(self):
        """Initialize NATS connection and subscribe to subjects"""
        if not NATS_AVAILABLE:
            self.logger.warning("NATS not available, using mock mode")
            return
            
        try:
            # Connect to NATS
            self.nc = await nats.connect(self.nats_url)
            
            # Subscribe to relevant subjects
            for subject, handler in self.handlers.items():
                await self.nc.subscribe(subject, cb=handler)
                self.logger.info(f"Subscribed to NATS subject: {subject}")
                
            self.logger.info("POD NATS bridge initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize NATS connection: {e}")
            raise

    async def cleanup(self):
        """Cleanup NATS connection"""
        if self.nc:
            await self.nc.close()
            self.logger.info("NATS connection closed")

    async def publish_campaign_start(self, campaign_data: Dict) -> str:
        """Publish campaign start event"""
        event_id = str(uuid.uuid4())
        campaign_id = campaign_data.get('campaign_id', str(uuid.uuid4()))
        
        event = PODCampaignEvent(
            event_id=event_id,
            campaign_id=campaign_id,
            topic_id=campaign_data['topic_id'],
            trending_topic=campaign_data['trending_topic'],
            satirical_angle=campaign_data['satirical_angle'],
            status=PODCampaignStatus.PENDING,
            timestamp=datetime.now(),
            metadata=campaign_data.get('metadata', {})
        )
        
        message = {
            'type': 'campaign_start',
            'event_id': event_id,
            'campaign_id': campaign_id,
            'data': asdict(event),
            'timestamp': datetime.now().isoformat()
        }
        
        await self._publish_message(self.subjects['campaign_start'], message)
        self.logger.info(f"Published campaign start: {campaign_id}")
        return campaign_id

    async def publish_design_ready(self, design_data: Dict) -> str:
        """Publish design ready event"""
        event_id = str(uuid.uuid4())
        
        message = {
            'type': 'design_ready',
            'event_id': event_id,
            'campaign_id': design_data['campaign_id'],
            'design_assets': design_data['design_assets'],
            'product_types': design_data['product_types'],
            'satirical_copy': design_data.get('satirical_copy', {}),
            'timestamp': datetime.now().isoformat()
        }
        
        await self._publish_message(self.subjects['design_ready'], message)
        self.logger.info(f"Published design ready for campaign: {design_data['campaign_id']}")
        return event_id

    async def publish_product_published(self, publish_data: Dict) -> str:
        """Publish product published event"""
        event_id = str(uuid.uuid4())
        
        message = {
            'type': 'product_published',
            'event_id': event_id,
            'campaign_id': publish_data['campaign_id'],
            'provider': publish_data['provider'],
            'product_id': publish_data['product_id'],
            'product_url': publish_data['product_url'],
            'product_type': publish_data['product_type'],
            'price': publish_data.get('price', 0.0),
            'timestamp': datetime.now().isoformat()
        }
        
        await self._publish_message(self.subjects['product_published'], message)
        self.logger.info(f"Published product published: {publish_data['product_id']} on {publish_data['provider']}")
        return event_id

    async def publish_product_failed(self, failure_data: Dict) -> str:
        """Publish product failed event"""
        event_id = str(uuid.uuid4())
        
        message = {
            'type': 'product_failed',
            'event_id': event_id,
            'campaign_id': failure_data['campaign_id'],
            'provider': failure_data['provider'],
            'product_type': failure_data['product_type'],
            'error_message': failure_data['error_message'],
            'retry_count': failure_data.get('retry_count', 0),
            'timestamp': datetime.now().isoformat()
        }
        
        await self._publish_message(self.subjects['product_failed'], message)
        self.logger.warning(f"Published product failed: {failure_data['provider']} - {failure_data['error_message']}")
        return event_id

    async def publish_campaign_analytics(self, analytics_data: Dict) -> str:
        """Publish campaign analytics event"""
        event_id = str(uuid.uuid4())
        
        message = {
            'type': 'campaign_analytics',
            'event_id': event_id,
            'campaign_id': analytics_data['campaign_id'],
            'performance_metrics': analytics_data['performance_metrics'],
            'provider_performance': analytics_data.get('provider_performance', {}),
            'social_engagement': analytics_data.get('social_engagement', {}),
            'timestamp': datetime.now().isoformat()
        }
        
        await self._publish_message(self.subjects['campaign_analytics'], message)
        self.logger.info(f"Published campaign analytics: {analytics_data['campaign_id']}")
        return event_id

    async def _publish_message(self, subject: str, message: Dict):
        """Publish message to NATS subject"""
        if not NATS_AVAILABLE:
            self.logger.info(f"Mock publish to {subject}: {json.dumps(message, indent=2)}")
            return
            
        try:
            message_json = json.dumps(message, default=str)
            await self.nc.publish(subject, message_json.encode())
            self.logger.debug(f"Published to {subject}: {message_json[:100]}...")
            
        except Exception as e:
            self.logger.error(f"Failed to publish to {subject}: {e}")
            raise

    async def _handle_campaign_start(self, msg):
        """Handle campaign start event"""
        try:
            data = json.loads(msg.data.decode())
            self.logger.info(f"Received campaign start: {data.get('campaign_id')}")
            
            # Forward to POD integration service
            # This would trigger the actual POD campaign creation
            await self._forward_to_pod_service(data)
            
        except Exception as e:
            self.logger.error(f"Error handling campaign start: {e}")

    async def _handle_design_ready(self, msg):
        """Handle design ready event"""
        try:
            data = json.loads(msg.data.decode())
            self.logger.info(f"Received design ready: {data.get('campaign_id')}")
            
            # Forward to POD integration service for product upload
            await self._forward_to_pod_service(data)
            
        except Exception as e:
            self.logger.error(f"Error handling design ready: {e}")

    async def _handle_product_published(self, msg):
        """Handle product published event"""
        try:
            data = json.loads(msg.data.decode())
            self.logger.info(f"Received product published: {data.get('product_id')} on {data.get('provider')}")
            
            # Forward to social media automation for promotion
            await self._forward_to_social_automation(data)
            
        except Exception as e:
            self.logger.error(f"Error handling product published: {e}")

    async def _handle_product_failed(self, msg):
        """Handle product failed event"""
        try:
            data = json.loads(msg.data.decode())
            self.logger.warning(f"Received product failed: {data.get('provider')} - {data.get('error_message')}")
            
            # Forward to campaign manager for retry logic
            await self._forward_to_campaign_manager(data)
            
        except Exception as e:
            self.logger.error(f"Error handling product failed: {e}")

    async def _forward_to_pod_service(self, data: Dict):
        """Forward event to POD integration service"""
        # This would make HTTP call to POD microservice
        self.logger.info(f"Forwarding to POD service: {data.get('type')}")
        # Implementation would depend on your POD microservice endpoint

    async def _forward_to_social_automation(self, data: Dict):
        """Forward to social media automation"""
        self.logger.info(f"Forwarding to social automation: {data.get('product_id')}")
        # This would trigger social media promotion

    async def _forward_to_campaign_manager(self, data: Dict):
        """Forward to campaign manager for retry/failure handling"""
        self.logger.info(f"Forwarding to campaign manager: {data.get('campaign_id')}")
        # This would handle retry logic or failure notifications

# Integration helper for existing waifu system
class WaifuPODIntegration:
    """Helper class to integrate POD system with existing waifu empire"""
    
    def __init__(self, nats_bridge: PODNATSBridge):
        self.nats_bridge = nats_bridge
        self.logger = logging.getLogger(__name__)

    async def trigger_pod_campaign(self, trending_topic_data: Dict) -> str:
        """Trigger POD campaign from trending topic"""
        try:
            # Extract relevant data from trending topic
            campaign_data = {
                'topic_id': trending_topic_data['id'],
                'trending_topic': trending_topic_data['topic'],
                'satirical_angle': trending_topic_data.get('satirical_angle', ''),
                'virality_score': trending_topic_data.get('virality_score', 0),
                'controversy_score': trending_topic_data.get('controversy_score', 0),
                'source': trending_topic_data.get('source', 'unknown'),
                'metadata': {
                    'news_urls': trending_topic_data.get('news_urls', []),
                    'social_mentions': trending_topic_data.get('social_mentions', 0),
                    'trending_duration': trending_topic_data.get('trending_duration', 0)
                }
            }
            
            # Publish campaign start event
            campaign_id = await self.nats_bridge.publish_campaign_start(campaign_data)
            self.logger.info(f"Triggered POD campaign: {campaign_id}")
            return campaign_id
            
        except Exception as e:
            self.logger.error(f"Failed to trigger POD campaign: {e}")
            raise

    async def publish_design_completion(self, design_data: Dict) -> str:
        """Publish design completion to trigger POD upload"""
        try:
            event_id = await self.nats_bridge.publish_design_ready(design_data)
            self.logger.info(f"Published design completion: {event_id}")
            return event_id
            
        except Exception as e:
            self.logger.error(f"Failed to publish design completion: {e}")
            raise

    async def publish_campaign_performance(self, campaign_id: str, performance_data: Dict) -> str:
        """Publish campaign performance analytics"""
        try:
            analytics_data = {
                'campaign_id': campaign_id,
                'performance_metrics': performance_data,
                'provider_performance': performance_data.get('providers', {}),
                'social_engagement': performance_data.get('social', {})
            }
            
            event_id = await self.nats_bridge.publish_campaign_analytics(analytics_data)
            self.logger.info(f"Published campaign analytics: {event_id}")
            return event_id
            
        except Exception as e:
            self.logger.error(f"Failed to publish campaign analytics: {e}")
            raise

# Usage example
async def main():
    """Example usage of POD NATS bridge"""
    
    # Initialize NATS bridge
    bridge = PODNATSBridge("nats://localhost:4222")
    await bridge.initialize()
    
    # Initialize integration helper
    integration = WaifuPODIntegration(bridge)
    
    try:
        # Example: Trigger POD campaign from trending topic
        trending_data = {
            'id': 'trend_001',
            'topic': 'AI Coffee Crisis',
            'satirical_angle': 'When AI tries to make coffee with USB cables',
            'virality_score': 85,
            'controversy_score': 30,
            'source': 'twitter',
            'news_urls': ['https://example.com/ai-coffee-news'],
            'social_mentions': 1250,
            'trending_duration': 3600
        }
        
        campaign_id = await integration.trigger_pod_campaign(trending_data)
        print(f"Started POD campaign: {campaign_id}")
        
        # Example: Publish design completion
        design_data = {
            'campaign_id': campaign_id,
            'design_assets': {
                'tshirt': '/path/to/tshirt_design.png',
                'mug': '/path/to/mug_design.png',
                'poster': '/path/to/poster_design.png'
            },
            'product_types': ['tshirt', 'mug', 'poster'],
            'satirical_copy': {
                'title': 'AI Coffee Crisis Collection',
                'description': 'When artificial intelligence meets caffeine addiction...',
                'hashtags': ['#AIFail', '#CoffeeProblems', '#TechHumor']
            }
        }
        
        design_event_id = await integration.publish_design_completion(design_data)
        print(f"Published design completion: {design_event_id}")
        
    finally:
        await bridge.cleanup()

if __name__ == "__main__":
    asyncio.run(main())