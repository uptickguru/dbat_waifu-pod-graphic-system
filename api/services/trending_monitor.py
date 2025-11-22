import asyncio
import aiohttp
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from dataclasses import dataclass
from urllib.parse import quote
import re

@dataclass
class TrendingTopic:
    topic: str
    source: str
    trend_score: float
    volume: int
    category: str
    keywords: List[str]
    timestamp: datetime
    sentiment: str
    related_topics: List[str]

@dataclass
class SatiricalOpportunity:
    original_topic: str
    satirical_angle: str
    target_audience: str
    controversy_level: float  # 0-1 scale
    potential_virality: float   # 0-1 scale
    art_style: str
    suggested_captions: List[str]

class TrendingNewsMonitor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = None
        self.trending_cache: Dict[str, List[TrendingTopic]] = {}
        self.satirical_history: Set[str] = set()  # Prevent duplicate satirical takes
        
        # API endpoints and configurations
        self.news_sources = {
            'google_trends': {
                'url': 'https://trends.google.com/trends/api/explore',
                'categories': ['all', 'entertainment', 'sports', 'politics', 'technology']
            },
            'twitter_trends': {
                'url': 'https://api.twitter.com/2/trends/available',
                'locations': [1, 23424977, 23424977]  # Global, US, Worldwide
            },
            'reddit_trending': {
                'url': 'https://www.reddit.com/r/all/hot.json',
                'subreddits': ['politics', 'worldnews', 'technology', 'entertainment', 'memes']
            },
            'news_api': {
                'url': 'https://newsapi.org/v2/top-headlines',
                'sources': ['google-news', 'bbc-news', 'cnn', 'reuters']
            }
        }
        
        # Satirical angle templates
        self.satirical_templates = [
            {
                'pattern': 'politics',
                'angles': [
                    'absurd_policy_proposal',
                    'politician_as_cartoon_character',
                    'government_program_gone_wrong',
                    'bureaucracy_simplified'
                ]
            },
            {
                'pattern': 'technology',
                'angles': [
                    'ai_taking_over_mundane_tasks',
                    'tech_bro_stereotypes',
                    'startup_pitches_gone_wrong',
                    'social_media_addiction'
                ]
            },
            {
                'pattern': 'entertainment',
                'angles': [
                    'celebrity_overreaction',
                    'reality_tv_absurdity',
                    'streaming_service_proliferation',
                    'remake_fatigue'
                ]
            },
            {
                'pattern': 'sports',
                'angles': [
                    'sports_fandom_extremes',
                    'athlete_social_media',
                    'sports_commentary_cliches',
                    'fitness_trends_gone_wrong'
                ]
            }
        ]

    async def initialize(self):
        """Initialize aiohttp session"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )

    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()

    async def fetch_google_trends(self) -> List[TrendingTopic]:
        """Fetch trending topics from Google Trends"""
        try:
            # Note: Google Trends requires more complex API integration
            # This is a simplified version using RSS feed approach
            topics = []
            
            # Simulate Google Trends data (in production, use proper API)
            mock_trends = [
                {'topic': 'AI Regulation Debate', 'score': 95, 'volume': 50000},
                {'topic': 'Climate Summit 2024', 'score': 88, 'volume': 35000},
                {'topic': 'Tech CEO Controversy', 'score': 92, 'volume': 42000},
                {'topic': 'Social Media Ban Proposal', 'score': 78, 'volume': 28000},
                {'topic': 'Celebrity Breakup Drama', 'score': 85, 'volume': 38000}
            ]
            
            for trend in mock_trends:
                topic = TrendingTopic(
                    topic=trend['topic'],
                    source='google_trends',
                    trend_score=trend['score'],
                    volume=trend['volume'],
                    category=self._categorize_topic(trend['topic']),
                    keywords=self._extract_keywords(trend['topic']),
                    timestamp=datetime.now(),
                    sentiment=self._analyze_sentiment(trend['topic']),
                    related_topics=self._find_related_topics(trend['topic'])
                )
                topics.append(topic)
            
            return topics
            
        except Exception as e:
            self.logger.error(f"Error fetching Google Trends: {e}")
            return []

    async def fetch_twitter_trends(self) -> List[TrendingTopic]:
        """Fetch trending topics from Twitter"""
        try:
            # Note: Requires Twitter API v2 credentials
            # This is a simulation for development
            topics = []
            
            mock_twitter_trends = [
                {'topic': '#AIGoneWrong', 'score': 90, 'volume': 45000},
                {'topic': '#PoliticianSaysWhat', 'score': 85, 'volume': 32000},
                {'topic': '#TechFailFriday', 'score': 82, 'volume': 28000},
                {'topic': '#CelebrityLogic', 'score': 88, 'volume': 38000},
                {'topic': '#CorporateSpeak', 'score': 75, 'volume': 22000}
            ]
            
            for trend in mock_twitter_trends:
                topic = TrendingTopic(
                    topic=trend['topic'].replace('#', ''),
                    source='twitter',
                    trend_score=trend['score'],
                    volume=trend['volume'],
                    category=self._categorize_topic(trend['topic']),
                    keywords=self._extract_keywords(trend['topic']),
                    timestamp=datetime.now(),
                    sentiment=self._analyze_sentiment(trend['topic']),
                    related_topics=self._find_related_topics(trend['topic'])
                )
                topics.append(topic)
            
            return topics
            
        except Exception as e:
            self.logger.error(f"Error fetching Twitter trends: {e}")
            return []

    async def fetch_reddit_trending(self) -> List[TrendingTopic]:
        """Fetch trending topics from Reddit"""
        try:
            topics = []
            
            # Mock Reddit trending data
            mock_reddit = [
                {'topic': 'AI Art Controversy Sparks Debate', 'score': 89, 'volume': 41000},
                {'topic': 'Government Program Backfires Spectacularly', 'score': 91, 'volume': 47000},
                {'topic': 'Tech Company Makes Questionable Decision', 'score': 86, 'volume': 33000},
                {'topic': 'Celebrity Says Something Outrageous', 'score': 84, 'volume': 31000},
                {'topic': 'Corporate PR Disaster Unfolds', 'score': 87, 'volume': 36000}
            ]
            
            for trend in mock_reddit:
                topic = TrendingTopic(
                    topic=trend['topic'],
                    source='reddit',
                    trend_score=trend['score'],
                    volume=trend['volume'],
                    category=self._categorize_topic(trend['topic']),
                    keywords=self._extract_keywords(trend['topic']),
                    timestamp=datetime.now(),
                    sentiment=self._analyze_sentiment(trend['topic']),
                    related_topics=self._find_related_topics(trend['topic'])
                )
                topics.append(topic)
            
            return topics
            
        except Exception as e:
            self.logger.error(f"Error fetching Reddit trends: {e}")
            return []

    def _categorize_topic(self, topic: str) -> str:
        """Categorize topic for better satirical targeting"""
        topic_lower = topic.lower()
        
        if any(word in topic_lower for word in ['politics', 'government', 'election', 'policy', 'senate', 'congress']):
            return 'politics'
        elif any(word in topic_lower for word in ['tech', 'ai', 'startup', 'silicon', 'app', 'software']):
            return 'technology'
        elif any(word in topic_lower for word in ['celebrity', 'movie', 'tv', 'show', 'actor', 'music']):
            return 'entertainment'
        elif any(word in topic_lower for word in ['sports', 'game', 'team', 'player', 'championship']):
            return 'sports'
        else:
            return 'general'

    def _extract_keywords(self, topic: str) -> List[str]:
        """Extract key terms for art generation"""
        # Simple keyword extraction
        words = re.findall(r'\b[A-Za-z]{3,}\b', topic.lower())
        return list(set(words))[:5]  # Return top 5 unique keywords

    def _analyze_sentiment(self, topic: str) -> str:
        """Analyze sentiment for controversy assessment"""
        negative_words = ['controversy', 'backfire', 'disaster', 'fail', 'wrong', 'outrageous', 'questionable']
        positive_words = ['success', 'breakthrough', 'amazing', 'incredible', 'fantastic']
        
        topic_lower = topic.lower()
        
        negative_count = sum(1 for word in negative_words if word in topic_lower)
        positive_count = sum(1 for word in positive_words if word in topic_lower)
        
        if negative_count > positive_count:
            return 'negative'
        elif positive_count > negative_count:
            return 'positive'
        else:
            return 'neutral'

    def _find_related_topics(self, topic: str) -> List[str]:
        """Find related topics for broader satirical opportunities"""
        # Simple related topic generation based on keywords
        related = []
        if 'ai' in topic.lower():
            related.extend(['machine learning', 'automation', 'robotics', 'future of work'])
        if 'politics' in topic.lower():
            related.extend(['bureaucracy', 'election campaigns', 'policy debates'])
        if 'tech' in topic.lower():
            related.extend(['startup culture', 'tech bubbles', 'innovation hype'])
        
        return related[:3]  # Return top 3 related topics

    async def get_all_trending_topics(self) -> List[TrendingTopic]:
        """Fetch trending topics from all sources"""
        tasks = [
            self.fetch_google_trends(),
            self.fetch_twitter_trends(),
            self.fetch_reddit_trending()
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        all_topics = []
        for result in results:
            if isinstance(result, list):
                all_topics.extend(result)
            else:
                self.logger.error(f"Error in trending fetch: {result}")
        
        # Sort by trend score
        all_topics.sort(key=lambda x: x.trend_score, reverse=True)
        
        return all_topics

    def generate_satirical_opportunities(self, topics: List[TrendingTopic]) -> List[SatiricalOpportunity]:
        """Generate satirical art opportunities from trending topics"""
        opportunities = []
        
        for topic in topics:
            # Skip if we've already done a satirical take on this topic
            topic_hash = f"{topic.topic}_{topic.source}_{topic.timestamp.date()}"
            if topic_hash in self.satirical_history:
                continue
            
            # Generate satirical angles based on category
            satirical_angles = self._generate_satirical_angles(topic)
            
            for angle in satirical_angles:
                opportunity = SatiricalOpportunity(
                    original_topic=topic.topic,
                    satirical_angle=angle['angle'],
                    target_audience=angle['audience'],
                    controversy_level=angle['controversy'],
                    potential_virality=angle['virality'],
                    art_style=angle['art_style'],
                    suggested_captions=angle['captions']
                )
                opportunities.append(opportunity)
                
                # Mark as processed to avoid duplicates
                self.satirical_history.add(topic_hash)
        
        return opportunities

    def _generate_satirical_angles(self, topic: TrendingTopic) -> List[Dict]:
        """Generate specific satirical angles for a topic"""
        angles = []
        
        # Get templates for the category
        templates = [t for t in self.satirical_templates if t['pattern'] == topic.category]
        if not templates:
            templates = [{'angles': ['general_absurdity', 'exaggerated_consequences']}]
        
        template = templates[0]
        
        for angle_template in template['angles']:
            angle = self._create_specific_angle(topic, angle_template)
            angles.append(angle)
        
        return angles

    def _create_specific_angle(self, topic: TrendingTopic, angle_template: str) -> Dict:
        """Create a specific satirical angle with details"""
        base_controversy = 0.3 if topic.sentiment == 'negative' else 0.2
        
        angle_configs = {
            'absurd_policy_proposal': {
                'angle': f"What if {topic.topic} was solved by [absurd solution]?",
                'audience': 'political_satirists',
                'controversy': base_controversy + 0.2,
                'virality': 0.7,
                'art_style': 'political_cartoon',
                'captions': [
                    f"Breaking: {topic.topic} solved by [wild idea]!",
                    "When logic fails, try this instead!",
                    "Government efficiency at its finest!"
                ]
            },
            'ai_taking_over_mundane_tasks': {
                'angle': f"AI tries to handle {topic.topic} and fails hilariously",
                'audience': 'tech_enthusiasts',
                'controversy': base_controversy + 0.1,
                'virality': 0.8,
                'art_style': 'futuristic_surreal',
                'captions': [
                    "When AI meets human reality...",
                    "Robot revolution starts with [topic]!",
                    "Skynet's first mistake!"
                ]
            },
            'celebrity_overreaction': {
                'angle': f"Celebrities weigh in on {topic.topic} with predictable results",
                'audience': 'pop_culture_fans',
                'controversy': base_controversy + 0.15,
                'virality': 0.9,
                'art_style': 'glamorous_absurd',
                'captions': [
                    "Hollywood's take on [topic]!",
                    "When celebrities become experts...",
                    "Red carpet commentary on [topic]!"
                ]
            }
        }
        
        # Default configuration
        default_config = {
            'angle': f"The absurd truth about {topic.topic}",
            'audience': 'general_satirists',
            'controversy': base_controversy,
            'virality': 0.6,
            'art_style': 'whimsical_surreal',
            'captions': [
                f"You won't believe what happened with {topic.topic}!",
                "The internet reacts to [topic]!",
                "When [topic] meets reality!"
            ]
        }
        
        return angle_configs.get(angle_template, default_config)

    async def get_satirical_opportunities(self) -> List[SatiricalOpportunity]:
        """Get current satirical opportunities from trending topics"""
        trending_topics = await self.get_all_trending_topics()
        opportunities = self.generate_satirical_opportunities(trending_topics)
        
        # Sort by potential virality
        opportunities.sort(key=lambda x: x.potential_virality, reverse=True)
        
        return opportunities

    def get_opportunity_by_id(self, opportunity_id: str) -> Optional[SatiricalOpportunity]:
        """Get specific opportunity by ID (for processing)"""
        # This would typically query a database
        # For now, return None as opportunities are generated on-demand
        return None

# Usage example and testing
async def main():
    monitor = TrendingNewsMonitor()
    await monitor.initialize()
    
    try:
        # Get trending topics
        print("Fetching trending topics...")
        topics = await monitor.get_all_trending_topics()
        
        print(f"Found {len(topics)} trending topics:")
        for topic in topics[:5]:  # Show top 5
            print(f"- {topic.topic} ({topic.source}): {topic.trend_score}")
        
        # Generate satirical opportunities
        print("\nGenerating satirical opportunities...")
        opportunities = await monitor.get_satirical_opportunities()
        
        print(f"Generated {len(opportunities)} satirical opportunities:")
        for opp in opportunities[:3]:  # Show top 3
            print(f"- {opp.original_topic} -> {opp.satirical_angle}")
            print(f"  Style: {opp.art_style}, Virality: {opp.potential_virality:.2f}")
            print(f"  Caption: {opp.suggested_captions[0]}")
            print()
    
    finally:
        await monitor.cleanup()

if __name__ == "__main__":
    asyncio.run(main())