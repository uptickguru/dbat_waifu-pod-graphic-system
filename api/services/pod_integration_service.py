import asyncio
import aiohttp
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import base64

# Import existing services
from pod_api_aggregator import PODAPIManager, PODProduct, ProductType, PODService
from satirical_art_generator import SatiricalArtPipeline, GeneratedArtwork
from trending_monitor import TrendingNewsMonitor, SatiricalOpportunity
from pod_image_optimizer import PODImageOptimizer, PODProvider, ProductType as ImageProductType

@dataclass
class PODCampaign:
    campaign_id: str
    trending_topic: str
    satirical_angle: str
    artworks: List[GeneratedArtwork]
    products: List[PODProduct]
    pod_services: List[PODService]
    social_media_posts: List[Dict]
    status: str  # draft, active, completed, failed
    created_at: datetime
    launched_at: Optional[datetime]
    performance_metrics: Dict

@dataclass
class SocialMediaPost:
    platform: str  # twitter, instagram, facebook, tiktok, linkedin
    content: str
    image_data: Optional[bytes]
    hashtags: List[str]
    scheduled_time: datetime
    status: str  # scheduled, posted, failed
    engagement_metrics: Dict

class PODIntegrationService:
    """Main integration service that connects POD system with waifu empire"""
    
    def __init__(self, sdxl_endpoint: str, sdxl_key: str, chatgpt_key: str):
        self.pod_manager = PODAPIManager()
        self.art_pipeline = SatiricalArtPipeline(sdxl_endpoint, sdxl_key, chatgpt_key)
        self.trending_monitor = TrendingNewsMonitor()
        self.image_optimizer = PODImageOptimizer()
        self.logger = logging.getLogger(__name__)
        
        # Campaign tracking
        self.active_campaigns: Dict[str, PODCampaign] = {}
        self.campaign_history: List[PODCampaign] = []
        
        # Social media automation
        self.social_media_platforms = {
            'twitter': self._init_twitter_api,
            'instagram': self._init_instagram_api,
            'facebook': self._init_facebook_api,
            'tiktok': self._init_tiktok_api,
            'linkedin': self._init_linkedin_api
        }
        
        # Integration with existing waifu empire
        self.nats_bridge = None  # Will connect to existing NATS system
        self.n8n_webhook_url = None  # Will connect to existing n8n workflows

    async def initialize(self):
        """Initialize all services"""
        try:
            await self.art_pipeline.initialize()
            await self.trending_monitor.initialize()
            
            # Initialize configured POD services
            await self._initialize_pod_services()
            
            # Initialize social media APIs
            await self._initialize_social_media()
            
            self.logger.info("POD Integration Service initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing POD Integration Service: {e}")
            raise

    async def _initialize_pod_services(self):
        """Initialize POD services with API keys from environment/config"""
        # These would come from your admin dashboard or environment variables
        pod_configs = [
            (PODService.PRINTIFY, "your_printify_api_key"),
            (PODService.PRINTFUL, "your_printful_api_key"),
            (PODService.GELATO, "your_gelato_api_key"),
            (PODService.PRODIGI, "your_prodigi_api_key"),
            (PODService.GOOTEN, "your_gooten_api_key"),
            (PODService.CUSTOMCAT, "your_customcat_api_key"),
            (PODService.SPOD, "your_spod_api_key"),
            (PODService.TEELAUNCH, "your_teelaunch_api_key"),
            (PODService.MERCHIZE, "your_merchize_api_key"),
            (PODService.GEARMENT, "your_gearment_api_key"),
            (PODService.JETPRINT, "your_jetprint_api_key")
        ]
        
        for service, api_key in pod_configs:
            if api_key and api_key != f"your_{service.value}_api_key":
                success = await self.pod_manager.initialize_service(service, api_key)
                if success:
                    self.logger.info(f"Initialized POD service: {service.value}")

    async def _initialize_social_media(self):
        """Initialize social media APIs"""
        # Initialize social media platforms with API keys
        social_configs = {
            'twitter': 'your_twitter_api_key',
            'instagram': 'your_instagram_api_key',
            'facebook': 'your_facebook_api_key',
            'tiktok': 'your_tiktok_api_key',
            'linkedin': 'your_linkedin_api_key'
        }
        
        for platform, api_key in social_configs.items():
            if api_key and api_key != f"your_{platform}_api_key":
                await self.social_media_platforms[platform](api_key)

    async def _init_twitter_api(self, api_key: str):
        """Initialize Twitter API"""
        # Twitter API v2 initialization
        self.twitter_api_key = api_key
        self.logger.info("Twitter API initialized")

    async def _init_instagram_api(self, api_key: str):
        """Initialize Instagram Basic Display API"""
        self.instagram_api_key = api_key
        self.logger.info("Instagram API initialized")

    async def _init_facebook_api(self, api_key: str):
        """Initialize Facebook API"""
        self.facebook_api_key = api_key
        self.logger.info("Facebook API initialized")

    async def _init_tiktok_api(self, api_key: str):
        """Initialize TikTok API"""
        self.tiktok_api_key = api_key
        self.logger.info("TikTok API initialized")

    async def _init_linkedin_api(self, api_key: str):
        """Initialize LinkedIn API"""
        self.linkedin_api_key = api_key
        self.logger.info("LinkedIn API initialized")

    async def create_satirical_pod_campaign(self, 
                                            trending_topic: str = None, 
                                            custom_angle: str = None,
                                            target_products: List[ProductType] = None) -> str:
        """Create a complete satirical POD campaign"""
        try:
            campaign_id = f"pod_campaign_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Get trending opportunities if no specific topic provided
            if not trending_topic:
                opportunities = await self.trending_monitor.get_satirical_opportunities()
                if not opportunities:
                    raise Exception("No trending opportunities available")
                opportunity = opportunities[0]  # Take the top opportunity
            else:
                # Create custom opportunity
                opportunity = SatiricalOpportunity(
                    original_topic=trending_topic,
                    satirical_angle=custom_angle or f"Satirical take on {trending_topic}",
                    target_audience='general_satirists',
                    controversy_level=0.5,
                    potential_virality=0.7,
                    art_style='whimsical_surreal',
                    suggested_captions=[f"Funny take on {trending_topic}"]
                )
            
            # Generate satirical artworks
            artworks = await self._generate_campaign_artworks(opportunity)
            
            # Create POD products from artworks
            products = await self._create_pod_products(artworks, target_products)
            
            # Upload to POD services
            pod_results = await self._upload_to_pod_services(products)
            
            # Generate social media content
            social_posts = await self._generate_social_media_content(opportunity, artworks)
            
            # Create campaign
            campaign = PODCampaign(
                campaign_id=campaign_id,
                trending_topic=opportunity.original_topic,
                satirical_angle=opportunity.satirical_angle,
                artworks=artworks,
                products=products,
                pod_services=list(pod_results.keys()),
                social_media_posts=social_posts,
                status='active',
                created_at=datetime.now(),
                launched_at=datetime.now(),
                performance_metrics={
                    'pod_uploads': len([r for r in pod_results.values() if r]),
                    'total_services': len(pod_results),
                    'social_posts_generated': len(social_posts)
                }
            )
            
            self.active_campaigns[campaign_id] = campaign
            
            # Schedule social media posts
            await self._schedule_social_media_posts(campaign_id, social_posts)
            
            self.logger.info(f"Created POD campaign: {campaign_id}")
            return campaign_id
            
        except Exception as e:
            self.logger.error(f"Error creating POD campaign: {e}")
            raise

    async def _generate_campaign_artworks(self, opportunity: SatiricalOpportunity) -> List[GeneratedArtwork]:
        """Generate multiple artworks for a campaign"""
        artworks = []
        
        # Generate different variations
        art_styles = ['whimsical_surreal', 'political_cartoon', 'futuristic_surreal']
        target_products = ['tshirt', 'mug', 'poster']
        
        for i, (style, product) in enumerate(zip(art_styles, target_products)):
            try:
                artwork = await self.art_pipeline.generate_custom_artwork(
                    original_topic=opportunity.original_topic,
                    satirical_angle=opportunity.satirical_angle,
                    art_style=style,
                    target_product=product
                )
                artworks.append(artwork)
                
            except Exception as e:
                self.logger.error(f"Error generating artwork {i}: {e}")
                continue
        
        return artworks

    async def _create_pod_products(self, artworks: List[GeneratedArtwork], target_products: List[ProductType] = None) -> List[PODProduct]:
        """Create POD products from artworks with optimized images for each provider"""
        products = []
        
        if not target_products:
            target_products = [ProductType.TSHIRT, ProductType.MUG, ProductType.POSTER]
        
        for i, artwork in enumerate(artworks):
            for product_type in target_products:
                try:
                    # Map ProductType to ImageProductType for optimization
                    image_product_type = self._map_product_type(product_type)
                    
                    # Optimize image for each provider
                    optimized_images = {}
                    for provider in [PODProvider.PRINTIFY, PODProvider.PRINTFUL, PODProvider.GELATO]:
                        try:
                            optimized_image = self.image_optimizer.optimize_image_for_pod(
                                artwork.image_data, provider, image_product_type
                            )
                            optimized_images[provider] = optimized_image
                            self.logger.info(f"Optimized image for {provider.value} {product_type.value}")
                        except Exception as e:
                            self.logger.warning(f"Failed to optimize for {provider.value}: {e}")
                            # Use original image as fallback
                            optimized_images[provider] = artwork.image_data
                    
                    # Use Printify-optimized image as default (best compatibility)
                    default_image = optimized_images.get(PODProvider.PRINTIFY, artwork.image_data)
                    
                    product = PODProduct(
                        name=f"Satirical Art: {artwork.metadata['original_opportunity'][:30]}...",
                        description=f"{artwork.metadata['satirical_angle']} - {artwork.metadata['art_style']} style",
                        product_type=product_type,
                        sku=f"SAT-{artwork.opportunity_id[:8]}-{product_type.value[:3].upper()}",
                        price=self._get_product_price(product_type),
                        currency="USD",
                        image_data=default_image,
                        tags=["satirical", "trending", "art", artwork.metadata['art_style']],
                        categories=["humor", "pop_culture", "art"]
                    )
                    
                    # Store optimized images for provider-specific uploads
                    product.optimized_images = optimized_images
                    
                    products.append(product)
                    
                except Exception as e:
                    self.logger.error(f"Error creating POD product {i}: {e}")
                    continue
        
        return products

    def _map_product_type(self, product_type: ProductType) -> ImageProductType:
        """Map POD API ProductType to ImageOptimizer ProductType"""
        mapping = {
            ProductType.TSHIRT: ImageProductType.TSHIRT,
            ProductType.MUG: ImageProductType.MUG,
            ProductType.POSTER: ImageProductType.POSTER,
            ProductType.HOODIE: ImageProductType.HOODIE,
            ProductType.TOTE_BAG: ImageProductType.TOTE_BAG,
            ProductType.PHONE_CASE: ImageProductType.PHONE_CASE,
            ProductType.STICKER: ImageProductType.STICKER,
            ProductType.PILLOW: ImageProductType.PILLOW
        }
        return mapping.get(product_type, ImageProductType.TSHIRT)

    def _get_product_price(self, product_type: ProductType) -> float:
        """Get base price for product type"""
        pricing = {
            ProductType.TSHIRT: 24.99,
            ProductType.MUG: 16.99,
            ProductType.POSTER: 19.99,
            ProductType.STICKER: 4.99,
            ProductType.PHONE_CASE: 29.99,
            ProductType.HOODIE: 39.99,
            ProductType.TOTE_BAG: 22.99,
            ProductType.PILLOW: 27.99
        }
        return pricing.get(product_type, 24.99)

    async def _upload_to_pod_services(self, products: List[PODProduct]) -> Dict[PODService, List[str]]:
        """Upload products to all configured POD services using provider-specific optimized images"""
        results = {}
        
        for product in products:
            try:
                # Check if we have optimized images for specific providers
                if hasattr(product, 'optimized_images'):
                    # Upload with provider-specific images
                    for service in [PODService.PRINTIFY, PODService.PRINTFUL, PODService.GELATO]:
                        try:
                            # Get the optimized image for this service
                            service_provider_map = {
                                PODService.PRINTIFY: PODProvider.PRINTIFY,
                                PODService.PRINTFUL: PODProvider.PRINTFUL,
                                PODService.GELATO: PODProvider.GELATO
                            }
                            
                            provider = service_provider_map.get(service)
                            if provider and provider in product.optimized_images:
                                # Temporarily replace image with optimized version
                                original_image = product.image_data
                                product.image_data = product.optimized_images[provider]
                                
                                # Upload to specific service
                                if service not in results:
                                    results[service] = []
                                
                                # Use individual service upload instead of upload_to_all
                                service_instance = self.pod_manager.services.get(service)
                                if service_instance:
                                    product_id = await service_instance.upload_product(product)
                                    if product_id:
                                        results[service].append(product_id)
                                        self.logger.info(f"Uploaded to {service.value}: {product_id}")
                                
                                # Restore original image
                                product.image_data = original_image
                                
                        except Exception as e:
                            self.logger.warning(f"Failed to upload to {service.value}: {e}")
                            continue
                else:
                    # Fallback to original upload method
                    upload_results = await self.pod_manager.upload_product_to_all(product)
                    
                    # Organize results by service
                    for service, product_id in upload_results.items():
                        if service not in results:
                            results[service] = []
                        if product_id:
                            results[service].append(product_id)
                
            except Exception as e:
                self.logger.error(f"Error uploading product to POD services: {e}")
                continue
        
        return results

    async def _generate_social_media_content(self, opportunity: SatiricalOpportunity, artworks: List[GeneratedArtwork]) -> List[Dict]:
        """Generate social media content for the campaign"""
        posts = []
        
        # Platform-specific content generation
        platforms = ['twitter', 'instagram', 'facebook', 'tiktok', 'linkedin']
        
        for platform in platforms:
            try:
                post_content = await self._generate_platform_specific_content(opportunity, artworks[0], platform)
                posts.append(post_content)
                
            except Exception as e:
                self.logger.error(f"Error generating content for {platform}: {e}")
                continue
        
        return posts

    async def _generate_platform_specific_content(self, opportunity: SatiricalOpportunity, artwork: GeneratedArtwork, platform: str) -> Dict:
        """Generate platform-specific social media content"""
        base_caption = opportunity.suggested_captions[0] if opportunity.suggested_captions else opportunity.satirical_angle
        
        platform_configs = {
            'twitter': {
                'max_length': 280,
                'hashtags': ['#satire', '#trending', '#funny', '#art', '#merch'],
                'tone': 'witty and concise'
            },
            'instagram': {
                'max_length': 2200,
                'hashtags': ['#satiricalart', '#trendingnow', '#funnymemes', '#artmerch', '#popculture'],
                'tone': 'visual and engaging'
            },
            'facebook': {
                'max_length': 63206,
                'hashtags': ['#satire', '#currentevents', '#funnyart', '#merchandise'],
                'tone': 'informative and entertaining'
            },
            'tiktok': {
                'max_length': 150,
                'hashtags': ['#satire', '#trending', '#fyp', '#funny', '#art'],
                'tone': 'trendy and viral'
            },
            'linkedin': {
                'max_length': 3000,
                'hashtags': ['#satire', '#currentaffairs', '#creativeindustry', '#merchbusiness'],
                'tone': 'professional but witty'
            }
        }
        
        config = platform_configs.get(platform, platform_configs['twitter'])
        
        # Generate platform-specific content
        content = f"{base_caption}"
        if len(content) > config['max_length'] - len(' '.join(config['hashtags'])):
            content = content[:config['max_length'] - len(' '.join(config['hashtags'])) - 10] + "..."
        
        content += ' ' + ' '.join(config['hashtags'])
        
        return {
            'platform': platform,
            'content': content,
            'image_data': artwork.image_data,
            'hashtags': config['hashtags'],
            'scheduled_time': datetime.now(),  # Can be customized for optimal posting times
            'status': 'scheduled',
            'engagement_metrics': {}
        }

    async def _schedule_social_media_posts(self, campaign_id: str, posts: List[Dict]):
        """Schedule social media posts for optimal engagement"""
        try:
            # Calculate optimal posting times (simplified)
            optimal_times = self._calculate_optimal_posting_times()
            
            for i, post in enumerate(posts):
                if i < len(optimal_times):
                    post['scheduled_time'] = optimal_times[i]
                
                # Schedule the post (would integrate with platform APIs)
                await self._schedule_platform_post(post)
                
            self.logger.info(f"Scheduled {len(posts)} social media posts for campaign {campaign_id}")
            
        except Exception as e:
            self.logger.error(f"Error scheduling social media posts: {e}")

    def _calculate_optimal_posting_times(self) -> List[datetime]:
        """Calculate optimal posting times based on engagement data"""
        # Simplified optimal times (in reality, this would use analytics)
        from datetime import timedelta
        
        base_time = datetime.now()
        optimal_times = []
        
        # Spread posts across peak engagement hours
        peak_hours = [9, 12, 15, 18, 21]  # 9 AM, 12 PM, 3 PM, 6 PM, 9 PM
        
        for hour in peak_hours:
            optimal_time = base_time.replace(hour=hour, minute=0, second=0)
            if optimal_time < base_time:
                optimal_time += timedelta(days=1)
            optimal_times.append(optimal_time)
        
        return optimal_times

    async def _schedule_platform_post(self, post: Dict):
        """Schedule a post on a specific platform"""
        try:
            # This would integrate with actual social media APIs
            # For now, just log the scheduling
            self.logger.info(f"Scheduled {post['platform']} post for {post['scheduled_time']}")
            
            # In production, this would:
            # 1. Authenticate with the platform API
            # 2. Upload image if present
            # 3. Schedule the post content
            # 4. Return post ID for tracking
            
        except Exception as e:
            self.logger.error(f"Error scheduling {post['platform']} post: {e}")
            post['status'] = 'failed'

    async def get_campaign_performance(self, campaign_id: str) -> Dict:
        """Get performance metrics for a campaign"""
        campaign = self.active_campaigns.get(campaign_id)
        if not campaign:
            return {'error': 'Campaign not found'}
        
        return {
            'campaign_id': campaign_id,
            'status': campaign.status,
            'trending_topic': campaign.trending_topic,
            'total_artworks': len(campaign.artworks),
            'total_products': len(campaign.products),
            'pod_services': len(campaign.pod_services),
            'social_posts': len(campaign.social_media_posts),
            'performance_metrics': campaign.performance_metrics,
            'created_at': campaign.created_at.isoformat(),
            'launched_at': campaign.launched_at.isoformat() if campaign.launched_at else None
        }

    async def get_all_campaigns(self) -> List[Dict]:
        """Get all campaigns with basic info"""
        campaigns = []
        
        for campaign in self.active_campaigns.values():
            campaigns.append({
                'campaign_id': campaign.campaign_id,
                'trending_topic': campaign.trending_topic,
                'status': campaign.status,
                'total_products': len(campaign.products),
                'created_at': campaign.created_at.isoformat()
            })
        
        return campaigns

    async def cleanup(self):
        """Cleanup all services"""
        try:
            await self.art_pipeline.cleanup()
            await self.trending_monitor.cleanup()
            await self.pod_manager.cleanup()
            
            self.logger.info("POD Integration Service cleaned up")
            
        except Exception as e:
            self.logger.error(f"Error cleaning up POD Integration Service: {e}")

# Usage example
async def main():
    # Initialize service
    service = PODIntegrationService(
        sdxl_endpoint="http://localhost:7860",
        sdxl_key="your_sdxl_key",
        chatgpt_key="your_chatgpt_key"
    )
    
    await service.initialize()
    
    try:
        # Create a campaign
        print("Creating satirical POD campaign...")
        campaign_id = await service.create_satirical_pod_campaign(
            trending_topic="AI Taking Over Jobs",
            custom_angle="AI tries to be a barista and makes coffee with USB cables",
            target_products=[ProductType.TSHIRT, ProductType.MUG, ProductType.POSTER]
        )
        
        print(f"Created campaign: {campaign_id}")
        
        # Get campaign performance
        performance = await service.get_campaign_performance(campaign_id)
        print(f"Campaign performance: {json.dumps(performance, indent=2)}")
        
        # Get all campaigns
        all_campaigns = await service.get_all_campaigns()
        print(f"Total campaigns: {len(all_campaigns)}")
        
    finally:
        await service.cleanup()

if __name__ == "__main__":
    asyncio.run(main())