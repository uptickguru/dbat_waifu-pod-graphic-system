import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import base64
from abc import ABC, abstractmethod
import re

@dataclass
class SocialMediaPost:
    platform: str
    content: str
    image_data: Optional[bytes]
    hashtags: List[str]
    scheduled_time: datetime
    status: str  # draft, scheduled, posted, failed
    post_id: Optional[str] = None
    engagement_metrics: Dict = None
    created_at: datetime = None

@dataclass
class PlatformConfig:
    api_key: str
    api_secret: str = None
    access_token: str = None
    base_url: str
    rate_limit: int = 100
    max_characters: int = 280
    supports_images: bool = True
    supports_videos: bool = False
    posting_hours: List[int] = None  # Optimal hours for posting

class SocialMediaPlatform(ABC):
    """Abstract base class for social media platforms"""
    
    def __init__(self, config: PlatformConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.session = None

    async def initialize(self):
        """Initialize HTTP session"""
        headers = {
            'Authorization': f'Bearer {self.config.access_token or self.config.api_key}',
            'Content-Type': 'application/json'
        }
        
        self.session = aiohttp.ClientSession(
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=30)
        )

    async def cleanup(self):
        """Cleanup HTTP session"""
        if self.session:
            await self.session.close()

    @abstractmethod
    async def post_content(self, post: SocialMediaPost) -> str:
        """Post content to platform and return post ID"""
        pass

    @abstractmethod
    async def get_post_metrics(self, post_id: str) -> Dict:
        """Get engagement metrics for a post"""
        pass

    @abstractmethod
    async def delete_post(self, post_id: str) -> bool:
        """Delete a post"""
        pass

    @abstractmethod
    def optimize_content(self, content: str, hashtags: List[str]) -> str:
        """Optimize content for platform constraints"""
        pass

class TwitterPlatform(SocialMediaPlatform):
    """Twitter API integration"""
    
    def __init__(self, config: PlatformConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://api.twitter.com/2"
        self.max_characters = 280

    async def post_content(self, post: SocialMediaPost) -> str:
        """Post content to Twitter"""
        try:
            # Optimize content for Twitter
            optimized_content = self.optimize_content(post.content, post.hashtags)
            
            # Prepare tweet data
            tweet_data = {
                'text': optimized_content
            }
            
            # If image is provided, upload it first
            media_id = None
            if post.image_data and self.config.supports_images:
                media_id = await self._upload_media(post.image_data)
                if media_id:
                    tweet_data['media'] = {'media_ids': [media_id]}
            
            # Post the tweet
            async with self.session.post(f"{self.base_url}/tweets", json=tweet_data) as response:
                if response.status == 201:
                    result = await response.json()
                    return result['data']['id']
                else:
                    error_text = await response.text()
                    raise Exception(f"Twitter API error: {response.status} - {error_text}")
                    
        except Exception as e:
            self.logger.error(f"Error posting to Twitter: {e}")
            raise

    async def _upload_media(self, image_data: bytes) -> Optional[str]:
        """Upload image to Twitter"""
        try:
            # Convert to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            # Upload media
            media_data = {
                'media_data': image_base64,
                'media_category': 'tweet_image'
            }
            
            async with self.session.post(f"{self.base_url}/media", json=media_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['data']['id']
                return None
                
        except Exception as e:
            self.logger.error(f"Error uploading Twitter media: {e}")
            return None

    async def get_post_metrics(self, post_id: str) -> Dict:
        """Get Twitter post metrics"""
        try:
            # Get tweet metrics
            async with self.session.get(f"{self.base_url}/tweets/{post_id}?tweet.fields=public_metrics,created_at") as response:
                if response.status == 200:
                    result = await response.json()
                    metrics = result['data']['public_metrics']
                    return {
                        'likes': metrics.get('like_count', 0),
                        'retweets': metrics.get('retweet_count', 0),
                        'replies': metrics.get('reply_count', 0),
                        'impressions': metrics.get('impression_count', 0),
                        'created_at': result['data'].get('created_at')
                    }
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting Twitter metrics: {e}")
            return {}

    async def delete_post(self, post_id: str) -> bool:
        """Delete Twitter post"""
        try:
            async with self.session.delete(f"{self.base_url}/tweets/{post_id}") as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error deleting Twitter post: {e}")
            return False

    def optimize_content(self, content: str, hashtags: List[str]) -> str:
        """Optimize content for Twitter character limit"""
        # Add hashtags
        hashtag_string = ' '.join([f"#{tag.replace(' ', '')}" for tag in hashtags[:3]])  # Max 3 hashtags
        
        # Combine content and hashtags
        full_content = f"{content} {hashtag_string}".strip()
        
        # Truncate if too long
        if len(full_content) > self.max_characters:
            # Leave room for hashtags
            max_content_length = self.max_characters - len(hashtag_string) - 1
            content = content[:max_content_length].rsplit(' ', 1)[0] + "…"
            full_content = f"{content} {hashtag_string}".strip()
        
        return full_content

class InstagramPlatform(SocialMediaPlatform):
    """Instagram Basic Display API integration"""
    
    def __init__(self, config: PlatformConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://graph.instagram.com/v18.0"
        self.max_characters = 2200

    async def post_content(self, post: SocialMediaPost) -> str:
        """Post content to Instagram"""
        try:
            # Instagram requires image for posts
            if not post.image_data:
                raise Exception("Instagram requires an image for posts")
            
            # Upload image first
            media_id = await self._upload_media(post.image_data, post.content)
            if not media_id:
                raise Exception("Failed to upload Instagram media")
            
            # Publish the media
            publish_data = {
                'creation_id': media_id
            }
            
            async with self.session.post(f"{self.base_url}/me/media_publish", json=publish_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['id']
                else:
                    error_text = await response.text()
                    raise Exception(f"Instagram API error: {response.status} - {error_text}")
                    
        except Exception as e:
            self.logger.error(f"Error posting to Instagram: {e}")
            raise

    async def _upload_media(self, image_data: bytes, caption: str) -> Optional[str]:
        """Upload image to Instagram"""
        try:
            # Convert to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            # Upload media
            media_data = {
                'image_data': image_base64,
                'caption': self.optimize_content(caption, []),  # Hashtags go in caption
                'media_type': 'IMAGE'
            }
            
            async with self.session.post(f"{self.base_url}/me/media", json=media_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['id']
                return None
                
        except Exception as e:
            self.logger.error(f"Error uploading Instagram media: {e}")
            return None

    async def get_post_metrics(self, post_id: str) -> Dict:
        """Get Instagram post metrics"""
        try:
            # Get media insights
            async with self.session.get(f"{self.base_url}/{post_id}/insights?metric=likes,comments,reach,saved") as response:
                if response.status == 200:
                    result = await response.json()
                    metrics = {}
                    for insight in result.get('data', []):
                        metrics[insight['name']] = insight['values'][0]['value']
                    
                    return {
                        'likes': metrics.get('likes', 0),
                        'comments': metrics.get('comments', 0),
                        'reach': metrics.get('reach', 0),
                        'saves': metrics.get('saved', 0)
                    }
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting Instagram metrics: {e}")
            return {}

    async def delete_post(self, post_id: str) -> bool:
        """Delete Instagram post"""
        try:
            async with self.session.delete(f"{self.base_url}/{post_id}") as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error deleting Instagram post: {e}")
            return False

    def optimize_content(self, content: str, hashtags: List[str]) -> str:
        """Optimize content for Instagram"""
        # Add hashtags to content
        hashtag_string = ' '.join([f"#{tag.replace(' ', '')}" for tag in hashtags[:10]])  # Max 10 hashtags
        
        # Combine content and hashtags
        full_content = f"{content}\n\n{hashtag_string}".strip()
        
        # Truncate if too long
        if len(full_content) > self.max_characters:
            # Leave room for hashtags
            max_content_length = self.max_characters - len(hashtag_string) - 4
            content = content[:max_content_length].rsplit(' ', 1)[0] + "…"
            full_content = f"{content}\n\n{hashtag_string}".strip()
        
        return full_content

class FacebookPlatform(SocialMediaPlatform):
    """Facebook API integration"""
    
    def __init__(self, config: PlatformConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://graph.facebook.com/v18.0"
        self.max_characters = 63206

    async def post_content(self, post: SocialMediaPost) -> str:
        """Post content to Facebook"""
        try:
            # Optimize content for Facebook
            optimized_content = self.optimize_content(post.content, post.hashtags)
            
            # Prepare post data
            post_data = {
                'message': optimized_content
            }
            
            # If image is provided, upload it first
            if post.image_data and self.config.supports_images:
                media_id = await self._upload_photo(post.image_data)
                if media_id:
                    post_data['object_attachment'] = media_id
            
            # Post to Facebook page (requires page access token)
            async with self.session.post(f"{self.base_url}/me/feed", json=post_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['id']
                else:
                    error_text = await response.text()
                    raise Exception(f"Facebook API error: {response.status} - {error_text}")
                    
        except Exception as e:
            self.logger.error(f"Error posting to Facebook: {e}")
            raise

    async def _upload_photo(self, image_data: bytes) -> Optional[str]:
        """Upload photo to Facebook"""
        try:
            # Convert to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            # Upload photo
            photo_data = {
                'source': image_base64,
                'published': False  # Don't publish yet, just upload
            }
            
            async with self.session.post(f"{self.base_url}/me/photos", json=photo_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['id']
                return None
                
        except Exception as e:
            self.logger.error(f"Error uploading Facebook photo: {e}")
            return None

    async def get_post_metrics(self, post_id: str) -> Dict:
        """Get Facebook post metrics"""
        try:
            # Get post insights
            async with self.session.get(f"{self.base_url}/{post_id}?fields=likes.summary(true),comments.summary(true),shares") as response:
                if response.status == 200:
                    result = await response.json()
                    return {
                        'likes': result.get('likes', {}).get('summary', {}).get('total_count', 0),
                        'comments': result.get('comments', {}).get('summary', {}).get('total_count', 0),
                        'shares': result.get('shares', {}).get('count', 0),
                        'reach': 0  # Facebook doesn't provide reach in basic API
                    }
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting Facebook metrics: {e}")
            return {}

    async def delete_post(self, post_id: str) -> bool:
        """Delete Facebook post"""
        try:
            async with self.session.delete(f"{self.base_url}/{post_id}") as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error deleting Facebook post: {e}")
            return False

    def optimize_content(self, content: str, hashtags: List[str]) -> str:
        """Optimize content for Facebook"""
        # Facebook allows longer content, so we can be more descriptive
        hashtag_string = ' '.join([f"#{tag.replace(' ', '')}" for tag in hashtags[:5]])
        
        # Combine content and hashtags
        full_content = f"{content}\n\n{hashtag_string}".strip()
        
        # Truncate if too long (rarely needed for Facebook)
        if len(full_content) > self.max_characters:
            max_content_length = self.max_characters - len(hashtag_string) - 4
            content = content[:max_content_length].rsplit(' ', 1)[0] + "…"
            full_content = f"{content}\n\n{hashtag_string}".strip()
        
        return full_content

class TikTokPlatform(SocialMediaPlatform):
    """TikTok API integration"""
    
    def __init__(self, config: PlatformConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://open-api.tiktok.com/platform/v2"
        self.max_characters = 150

    async def post_content(self, post: SocialMediaPost) -> str:
        """Post content to TikTok"""
        try:
            # TikTok requires video, but we'll simulate image posting for now
            optimized_content = self.optimize_content(post.content, post.hashtags)
            
            # Prepare post data
            post_data = {
                'description': optimized_content,
                'privacy_type': 'public'
            }
            
            # Note: TikTok requires video upload, this is a simplified simulation
            async with self.session.post(f"{self.base_url}/post/publish/video/init/", json=post_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result.get('data', {}).get('publish_id', '')
                else:
                    error_text = await response.text()
                    raise Exception(f"TikTok API error: {response.status} - {error_text}")
                    
        except Exception as e:
            self.logger.error(f"Error posting to TikTok: {e}")
            raise

    async def get_post_metrics(self, post_id: str) -> Dict:
        """Get TikTok post metrics"""
        try:
            async with self.session.get(f"{self.base_url}/video/data/?video_ids={post_id}") as response:
                if response.status == 200:
                    result = await response.json()
                    video_data = result.get('data', {}).get('videos', [{}])[0]
                    return {
                        'likes': video_data.get('like_count', 0),
                        'comments': video_data.get('comment_count', 0),
                        'shares': video_data.get('share_count', 0),
                        'views': video_data.get('view_count', 0)
                    }
                return {}
                
        except Exception as e:
            self.logger.error(f"Error getting TikTok metrics: {e}")
            return {}

    async def delete_post(self, post_id: str) -> bool:
        """Delete TikTok post"""
        try:
            async with self.session.delete(f"{self.base_url}/video/delete/?video_id={post_id}") as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error deleting TikTok post: {e}")
            return False

    def optimize_content(self, content: str, hashtags: List[str]) -> str:
        """Optimize content for TikTok"""
        # TikTok favors trending hashtags and shorter, catchy content
        hashtag_string = ' '.join([f"#{tag.replace(' ', '')}" for tag in hashtags[:8]])
        
        # Make content more engaging for TikTok
        if len(content) > 50:
            content = content[:50] + "..."
        
        # Add trending elements
        full_content = f"{content} {hashtag_string}".strip()
        
        # Truncate if too long
        if len(full_content) > self.max_characters:
            max_content_length = self.max_characters - len(hashtag_string) - 1
            content = content[:max_content_length].strip()
            full_content = f"{content} {hashtag_string}".strip()
        
        return full_content

class LinkedInPlatform(SocialMediaPlatform):
    """LinkedIn API integration"""
    
    def __init__(self, config: PlatformConfig):
        super().__init__(config)
        self.base_url = config.base_url or "https://api.linkedin.com/v2"
        self.max_characters = 3000

    async def post_content(self, post: SocialMediaPost) -> str:
        """Post content to LinkedIn"""
        try:
            # Optimize content for LinkedIn
            optimized_content = self.optimize_content(post.content, post.hashtags)
            
            # Prepare post data
            post_data = {
                'author': 'urn:li:person:me',  # This should be actual person URN
                'lifecycleState': 'PUBLISHED',
                'specificContent': {
                    'com.linkedin.ugc.ShareContent': {
                        'shareCommentary': {
                            'text': optimized_content
                        },
                        'shareMediaCategory': 'NONE'
                    }
                },
                'visibility': {
                    'com.linkedin.ugc.MemberNetworkVisibility': 'PUBLIC'
                }
            }
            
            # If image is provided, add it
            if post.image_data and self.config.supports_images:
                media_id = await self._upload_image(post.image_data)
                if media_id:
                    post_data['specificContent']['com.linkedin.ugc.ShareContent']['shareMediaCategory'] = 'IMAGE'
                    post_data['specificContent']['com.linkedin.ugc.ShareContent']['media'] = [{
                        'status': 'READY',
                        'description': {
                            'text': 'Satirical art piece'
                        },
                        'media': media_id
                    }]
            
            async with self.session.post(f"{self.base_url}/ugcPosts", json=post_data) as response:
                if response.status == 201:
                    result = await response.json()
                    return result['id']
                else:
                    error_text = await response.text()
                    raise Exception(f"LinkedIn API error: {response.status} - {error_text}")
                    
        except Exception as e:
            self.logger.error(f"Error posting to LinkedIn: {e}")
            raise

    async def _upload_image(self, image_data: bytes) -> Optional[str]:
        """Upload image to LinkedIn"""
        try:
            # Register upload
            register_data = {
                'registerUploadRequest': {
                    'recipes': ['urn:li:digitalmediaRecipe:feedshare-image'],
                    'owner': 'urn:li:person:me',
                    'serviceRelationships': [{
                        'relationshipType': 'OWNER',
                        'identifier': 'urn:li:userGeneratedContent'
                    }]
                }
            }
            
            async with self.session.post(f"{self.base_url}/assets?action=registerUpload", json=register_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['value']['asset']
                return None
                
        except Exception as e:
            self.logger.error(f"Error uploading LinkedIn image: {e}")
            return None

    async def get_post_metrics(self, post_id: str) -> Dict:
        """Get LinkedIn post metrics"""
        try:
            # Get post analytics
            async with self.session.get(f"{self.base_url}/socialActions/{post_id}/likes") as response:
                likes = 0
                if response.status == 200:
                    result = await response.json()
                    likes = result.get('paging', {}).get('total', 0)
                
                return {
                    'likes': likes,
                    'comments': 0,  # LinkedIn API requires additional calls
                    'shares': 0,
                    'views': 0
                }
                
        except Exception as e:
            self.logger.error(f"Error getting LinkedIn metrics: {e}")
            return {}

    async def delete_post(self, post_id: str) -> bool:
        """Delete LinkedIn post"""
        try:
            async with self.session.delete(f"{self.base_url}/ugcPosts/{post_id}") as response:
                return response.status == 204
                
        except Exception as e:
            self.logger.error(f"Error deleting LinkedIn post: {e}")
            return False

    def optimize_content(self, content: str, hashtags: List[str]) -> str:
        """Optimize content for LinkedIn"""
        # LinkedIn favors professional, thought-provoking content
        hashtag_string = ' '.join([f"#{tag.replace(' ', '')}" for tag in hashtags[:3]])
        
        # Add professional context
        if 'satirical' in content.lower() or 'funny' in content.lower():
            content = f"A thought-provoking perspective on current trends: {content}"
        
        # Combine content and hashtags
        full_content = f"{content}\n\n{hashtag_string}".strip()
        
        # Truncate if too long (rarely needed for LinkedIn)
        if len(full_content) > self.max_characters:
            max_content_length = self.max_characters - len(hashtag_string) - 4
            content = content[:max_content_length].rsplit(' ', 1)[0] + "…"
            full_content = f"{content}\n\n{hashtag_string}".strip()
        
        return full_content

class SocialMediaAutomation:
    """Main social media automation service"""
    
    def __init__(self):
        self.platforms: Dict[str, SocialMediaPlatform] = {}
        self.scheduled_posts: List[SocialMediaPost] = []
        self.post_history: List[SocialMediaPost] = []
        self.logger = logging.getLogger(__name__)
        
        # Platform configurations
        self.platform_configs = {
            'twitter': {
                'base_url': 'https://api.twitter.com/2',
                'max_characters': 280,
                'supports_images': True,
                'supports_videos': True,
                'posting_hours': [9, 12, 15, 18, 21]
            },
            'instagram': {
                'base_url': 'https://graph.instagram.com/v18.0',
                'max_characters': 2200,
                'supports_images': True,
                'supports_videos': True,
                'posting_hours': [11, 14, 17, 20]
            },
            'facebook': {
                'base_url': 'https://graph.facebook.com/v18.0',
                'max_characters': 63206,
                'supports_images': True,
                'supports_videos': True,
                'posting_hours': [9, 13, 15, 18]
            },
            'tiktok': {
                'base_url': 'https://open-api.tiktok.com/platform/v2',
                'max_characters': 150,
                'supports_images': False,
                'supports_videos': True,
                'posting_hours': [10, 14, 18, 22]
            },
            'linkedin': {
                'base_url': 'https://api.linkedin.com/v2',
                'max_characters': 3000,
                'supports_images': True,
                'supports_videos': True,
                'posting_hours': [8, 12, 17]
            }
        }

    async def initialize_platform(self, platform: str, api_key: str, **kwargs) -> bool:
        """Initialize a social media platform"""
        try:
            if platform not in self.platform_configs:
                raise Exception(f"Unsupported platform: {platform}")
            
            config_data = self.platform_configs[platform]
            
            config = PlatformConfig(
                api_key=api_key,
                base_url=config_data.get('base_url'),
                max_characters=config_data.get('max_characters', 280),
                supports_images=config_data.get('supports_images', True),
                supports_videos=config_data.get('supports_videos', False),
                posting_hours=config_data.get('posting_hours', [12, 18]),
                **kwargs
            )
            
            # Create platform instance
            if platform == 'twitter':
                platform_instance = TwitterPlatform(config)
            elif platform == 'instagram':
                platform_instance = InstagramPlatform(config)
            elif platform == 'facebook':
                platform_instance = FacebookPlatform(config)
            elif platform == 'tiktok':
                platform_instance = TikTokPlatform(config)
            elif platform == 'linkedin':
                platform_instance = LinkedInPlatform(config)
            else:
                raise Exception(f"Platform implementation not found: {platform}")
            
            await platform_instance.initialize()
            self.platforms[platform] = platform_instance
            
            self.logger.info(f"Initialized social media platform: {platform}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error initializing platform {platform}: {e}")
            return False

    async def schedule_post(self, post: SocialMediaPost) -> bool:
        """Schedule a social media post"""
        try:
            if post.platform not in self.platforms:
                self.logger.error(f"Platform not initialized: {post.platform}")
                return False
            
            # Validate post
            if not self._validate_post(post):
                return False
            
            # Add to scheduled posts
            if not post.created_at:
                post.created_at = datetime.now()
            
            self.scheduled_posts.append(post)
            self.logger.info(f"Scheduled post for {post.platform} at {post.scheduled_time}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error scheduling post: {e}")
            return False

    def _validate_post(self, post: SocialMediaPost) -> bool:
        """Validate post content and requirements"""
        try:
            platform = self.platforms.get(post.platform)
            if not platform:
                return False
            
            # Check content length
            if len(post.content) > platform.config.max_characters:
                self.logger.error(f"Content too long for {post.platform}: {len(post.content)} > {platform.config.max_characters}")
                return False
            
            # Check image requirements
            if post.image_data and not platform.config.supports_images:
                self.logger.error(f"Platform {post.platform} doesn't support images")
                return False
            
            # Check if scheduled time is in the future
            if post.scheduled_time <= datetime.now():
                self.logger.error(f"Scheduled time must be in the future")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating post: {e}")
            return False

    async def publish_scheduled_posts(self) -> Dict[str, int]:
        """Publish posts that are scheduled for now"""
        results = {'published': 0, 'failed': 0, 'skipped': 0}
        current_time = datetime.now()
        
        # Find posts ready to publish
        posts_to_publish = []
        for post in self.scheduled_posts:
            if post.scheduled_time <= current_time and post.status == 'scheduled':
                posts_to_publish.append(post)
        
        # Publish posts
        for post in posts_to_publish:
            try:
                success = await self.publish_post(post)
                if success:
                    results['published'] += 1
                    self.post_history.append(post)
                    self.scheduled_posts.remove(post)
                else:
                    results['failed'] += 1
                    post.status = 'failed'
                    
            except Exception as e:
                self.logger.error(f"Error publishing post: {e}")
                results['failed'] += 1
                post.status = 'failed'
        
        self.logger.info(f"Published {results['published']} posts, {results['failed']} failed, {results['skipped']} skipped")
        return results

    async def publish_post(self, post: SocialMediaPost) -> bool:
        """Publish a post immediately"""
        try:
            platform = self.platforms.get(post.platform)
            if not platform:
                self.logger.error(f"Platform not available: {post.platform}")
                return False
            
            # Publish the post
            post_id = await platform.post_content(post)
            
            if post_id:
                post.post_id = post_id
                post.status = 'posted'
                post.scheduled_time = datetime.now()
                
                self.logger.info(f"Successfully published to {post.platform}: {post_id}")
                return True
            else:
                post.status = 'failed'
                self.logger.error(f"Failed to publish to {post.platform}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error publishing post: {e}")
            post.status = 'failed'
            return False

    async def get_post_analytics(self, post: SocialMediaPost) -> Dict:
        """Get analytics for a specific post"""
        try:
            platform = self.platforms.get(post.platform)
            if not platform or not post.post_id:
                return {}
            
            metrics = await platform.get_post_metrics(post.post_id)
            
            # Update post engagement metrics
            if post.engagement_metrics is None:
                post.engagement_metrics = {}
            
            post.engagement_metrics.update(metrics)
            post.engagement_metrics['last_updated'] = datetime.now().isoformat()
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error getting post analytics: {e}")
            return {}

    async def delete_post(self, post: SocialMediaPost) -> bool:
        """Delete a post from social media"""
        try:
            platform = self.platforms.get(post.platform)
            if not platform or not post.post_id:
                return False
            
            success = await platform.delete_post(post.post_id)
            
            if success:
                post.status = 'deleted'
                self.logger.info(f"Successfully deleted post from {post.platform}: {post.post_id}")
            else:
                self.logger.error(f"Failed to delete post from {post.platform}: {post.post_id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error deleting post: {e}")
            return False

    def calculate_optimal_posting_time(self, platform: str) -> datetime:
        """Calculate optimal posting time for a platform"""
        try:
            config = self.platform_configs.get(platform, {})
            posting_hours = config.get('posting_hours', [12, 18])
            
            now = datetime.now()
            
            # Find next optimal hour
            for hour in posting_hours:
                optimal_time = now.replace(hour=hour, minute=0, second=0, microsecond=0)
                if optimal_time > now:
                    return optimal_time
            
            # If no future optimal time today, use first hour tomorrow
            tomorrow = now + timedelta(days=1)
            return tomorrow.replace(hour=posting_hours[0], minute=0, second=0, microsecond=0)
            
        except Exception as e:
            self.logger.error(f"Error calculating optimal posting time: {e}")
            # Default to next hour
            return datetime.now() + timedelta(hours=1)

    def generate_hashtags(self, content: str, platform: str) -> List[str]:
        """Generate relevant hashtags based on content and platform"""
        try:
            # Extract keywords from content
            keywords = re.findall(r'\b[A-Za-z]{3,}\b', content.lower())
            
            # Platform-specific hashtag strategies
            platform_hashtags = {
                'twitter': ['#trending', '#viral', '#breaking'],
                'instagram': ['#instagood', '#photooftheday', '#picoftheday'],
                'facebook': ['#facebook', '#social', '#community'],
                'tiktok': ['#fyp', '#foryou', '#foryoupage'],
                'linkedin': ['#business', '#professional', '#industry']
            }
            
            # Generate hashtags from keywords
            hashtags = []
            for keyword in keywords[:5]:  # Take top 5 keywords
                if len(keyword) > 3:
                    hashtags.append(f"#{keyword}")
            
            # Add platform-specific hashtags
            platform_tags = platform_hashtags.get(platform, [])
            hashtags.extend(platform_tags)
            
            # Remove duplicates and limit based on platform
            unique_hashtags = list(set(hashtags))
            
            if platform == 'twitter':
                return unique_hashtags[:3]
            elif platform == 'instagram':
                return unique_hashtags[:10]
            elif platform == 'tiktok':
                return unique_hashtags[:8]
            else:
                return unique_hashtags[:5]
                
        except Exception as e:
            self.logger.error(f"Error generating hashtags: {e}")
            return ['#content', '#social']

    async def get_campaign_analytics(self, campaign_id: str) -> Dict:
        """Get analytics for all posts in a campaign"""
        try:
            campaign_posts = [post for post in self.post_history if hasattr(post, 'campaign_id') and post.campaign_id == campaign_id]
            
            total_engagement = {
                'likes': 0,
                'comments': 0,
                'shares': 0,
                'views': 0,
                'impressions': 0,
                'reach': 0
            }
            
            platform_breakdown = {}
            
            for post in campaign_posts:
                if post.engagement_metrics:
                    for metric, value in post.engagement_metrics.items():
                        if metric in total_engagement and isinstance(value, (int, float)):
                            total_engagement[metric] += value
                    
                    # Platform breakdown
                    if post.platform not in platform_breakdown:
                        platform_breakdown[post.platform] = {
                            'posts': 0,
                            'engagement': {k: 0 for k in total_engagement.keys()}
                        }
                    
                    platform_breakdown[post.platform]['posts'] += 1
                    for metric, value in post.engagement_metrics.items():
                        if metric in platform_breakdown[post.platform]['engagement'] and isinstance(value, (int, float)):
                            platform_breakdown[post.platform]['engagement'][metric] += value
            
            return {
                'campaign_id': campaign_id,
                'total_posts': len(campaign_posts),
                'total_engagement': total_engagement,
                'platform_breakdown': platform_breakdown,
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting campaign analytics: {e}")
            return {}

    async def cleanup(self):
        """Cleanup all platforms"""
        for platform in self.platforms.values():
            try:
                await platform.cleanup()
            except Exception as e:
                self.logger.error(f"Error cleaning up platform: {e}")

# Usage example
async def main():
    # Initialize social media automation
    sm_automation = SocialMediaAutomation()
    
    # Configure platforms (would use real API keys in production)
    platforms_to_init = [
        ('twitter', 'your_twitter_api_key'),
        ('instagram', 'your_instagram_api_key'),
        ('facebook', 'your_facebook_api_key'),
        ('tiktok', 'your_tiktok_api_key'),
        ('linkedin', 'your_linkedin_api_key')
    ]
    
    # Initialize platforms
    for platform, api_key in platforms_to_init:
        success = await sm_automation.initialize_platform(platform, api_key)
        print(f"Initialized {platform}: {success}")
    
    try:
        # Create sample posts
        sample_image_data = b'fake_image_data'  # Would be real image data
        
        posts = [
            SocialMediaPost(
                platform='twitter',
                content="Check out our new satirical art piece about AI taking over coffee shops!",
                image_data=sample_image_data,
                hashtags=['#satire', '#AI', '#coffee', '#art'],
                scheduled_time=datetime.now() + timedelta(minutes=5),
                status='scheduled'
            ),
            SocialMediaPost(
                platform='instagram',
                content="When AI tries to be a barista... hilarious results! Get this design on merch.",
                image_data=sample_image_data,
                hashtags=['#satiricalart', '#AI', '#barista', '#merch', '#funnymemes'],
                scheduled_time=datetime.now() + timedelta(minutes=10),
                status='scheduled'
            )
        ]
        
        # Schedule posts
        for post in posts:
            success = await sm_automation.schedule_post(post)
            print(f"Scheduled {post.platform} post: {success}")
        
        # Publish scheduled posts
        results = await sm_automation.publish_scheduled_posts()
        print(f"Publishing results: {results}")
        
        # Get analytics for a post
        if posts and posts[0].post_id:
            analytics = await sm_automation.get_post_analytics(posts[0])
            print(f"Post analytics: {analytics}")
        
        # Generate hashtags for content
        hashtags = sm_automation.generate_hashtags("AI art satire coffee trending", 'twitter')
        print(f"Generated hashtags: {hashtags}")
        
        # Calculate optimal posting time
        optimal_time = sm_automation.calculate_optimal_posting_time('instagram')
        print(f"Optimal posting time for Instagram: {optimal_time}")
    
    finally:
        await sm_automation.cleanup()

if __name__ == "__main__":
    asyncio.run(main())