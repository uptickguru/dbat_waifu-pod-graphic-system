import asyncio
import aiohttp
import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from PIL import Image, ImageDraw, ImageFont
import io
import base64
from abc import ABC, abstractmethod

# Import the trending monitor classes
from trending_monitor import TrendingTopic, SatiricalOpportunity, TrendingNewsMonitor

@dataclass
class GeneratedArtwork:
    image_data: bytes
    prompt: str
    art_style: str
    opportunity_id: str
    metadata: Dict
    generation_time: datetime
    quality_score: float

@dataclass
class ArtGenerationRequest:
    opportunity: SatiricalOpportunity
    art_style: str
    size: Tuple[int, int]
    color_palette: List[str]
    complexity: str  # simple, medium, complex
    target_product: str  # tshirt, mug, poster, etc.

class SatiricalArtGenerator(ABC):
    """Abstract base class for satirical art generation"""
    
    @abstractmethod
    async def generate_artwork(self, request: ArtGenerationRequest) -> GeneratedArtwork:
        pass
    
    @abstractmethod
    def get_supported_styles(self) -> List[str]:
        pass

class SDXLSatiricalGenerator(SatiricalArtGenerator):
    """SDXL-based satirical art generator"""
    
    def __init__(self, api_endpoint: str, api_key: str):
        self.api_endpoint = api_endpoint
        self.api_key = api_key
        self.logger = logging.getLogger(__name__)
        
        # Satirical art style templates
        self.style_templates = {
            'political_cartoon': {
                'prompt_prefix': 'political cartoon style, exaggerated features, bold lines, satirical,',
                'negative_prompt': 'realistic, photorealistic, serious, boring',
                'style_keywords': ['caricature', 'satirical', 'exaggerated', 'humorous']
            },
            'futuristic_surreal': {
                'prompt_prefix': 'futuristic surreal art, cyberpunk elements, absurd technology,',
                'negative_prompt': 'realistic, historical, old-fashioned',
                'style_keywords': ['futuristic', 'surreal', 'cyberpunk', 'absurd']
            },
            'glamorous_absurd': {
                'prompt_prefix': 'glamorous absurd style, celebrity culture parody, over-the-top fashion,',
                'negative_prompt': 'casual, normal, understated',
                'style_keywords': ['glamorous', 'absurd', 'celebrity', 'over-the-top']
            },
            'whimsical_surreal': {
                'prompt_prefix': 'whimsical surreal style, dreamlike absurdity, playful nonsense,',
                'negative_prompt': 'serious, realistic, dark',
                'style_keywords': ['whimsical', 'surreal', 'playful', 'absurd']
            },
            'retro_sarcastic': {
                'prompt_prefix': 'retro sarcastic style, vintage advertising parody, ironic nostalgia,',
                'negative_prompt': 'modern, serious, genuine',
                'style_keywords': ['retro', 'vintage', 'sarcastic', 'ironic']
            }
        }
        
        # Product-specific optimizations
        self.product_optimizations = {
            'tshirt': {
                'size': (1024, 1024),
                'color_optimization': 'high_contrast',
                'detail_level': 'medium'
            },
            'mug': {
                'size': (1024, 1024),
                'color_optimization': 'vibrant',
                'detail_level': 'simple'
            },
            'poster': {
                'size': (1024, 1536),
                'color_optimization': 'detailed',
                'detail_level': 'complex'
            },
            'sticker': {
                'size': (512, 512),
                'color_optimization': 'bold',
                'detail_level': 'simple'
            }
        }

    async def generate_artwork(self, request: ArtGenerationRequest) -> GeneratedArtwork:
        """Generate satirical artwork using SDXL"""
        try:
            # Build the prompt
            prompt = self._build_satirical_prompt(request)
            
            # Get product optimization
            product_opt = self.product_optimizations.get(request.target_product, self.product_optimizations['tshirt'])
            
            # Prepare generation parameters
            generation_params = {
                'prompt': prompt,
                'negative_prompt': self.style_templates[request.art_style]['negative_prompt'],
                'width': product_opt['size'][0],
                'height': product_opt['size'][1],
                'num_inference_steps': 30,
                'guidance_scale': 8.0,
                'seed': -1,  # Random seed
                'sampler': 'DPM++ 2M Karras'
            }
            
            # Call SDXL API
            image_data = await self._call_sdxl_api(generation_params)
            
            # Post-process for product optimization
            processed_image = self._optimize_for_product(image_data, request.target_product)
            
            # Generate metadata
            metadata = {
                'original_opportunity': request.opportunity.original_topic,
                'satirical_angle': request.opportunity.satirical_angle,
                'art_style': request.art_style,
                'target_product': request.target_product,
                'generation_params': generation_params,
                'optimization_applied': product_opt
            }
            
            return GeneratedArtwork(
                image_data=processed_image,
                prompt=prompt,
                art_style=request.art_style,
                opportunity_id=f"satirical_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                metadata=metadata,
                generation_time=datetime.now(),
                quality_score=0.0  # Will be calculated by image grader
            )
            
        except Exception as e:
            self.logger.error(f"Error generating satirical artwork: {e}")
            raise

    def _build_satirical_prompt(self, request: ArtGenerationRequest) -> str:
        """Build a comprehensive satirical prompt"""
        opportunity = request.opportunity
        style_template = self.style_templates[request.art_style]
        
        # Base satirical concept
        base_concept = opportunity.satirical_angle
        
        # Add style-specific elements
        style_prefix = style_template['prompt_prefix']
        
        # Add product-specific elements
        product_elements = self._get_product_elements(request.target_product)
        
        # Add color palette if specified
        color_elements = f"color palette: {', '.join(request.color_palette)}, " if request.color_palette else ""
        
        # Add complexity level
        complexity_elements = self._get_complexity_elements(request.complexity)
        
        # Build final prompt
        prompt_parts = [
            style_prefix,
            base_concept,
            product_elements,
            color_elements,
            complexity_elements,
            "high quality, detailed, professional"
        ]
        
        return ', '.join(filter(None, prompt_parts))

    def _get_product_elements(self, product: str) -> str:
        """Get product-specific prompt elements"""
        product_elements = {
            'tshirt': 't-shirt design, wearable art, center composition',
            'mug': 'mug design, cylindrical composition, coffee theme',
            'poster': 'poster design, wall art, vertical composition',
            'sticker': 'sticker design, die-cut, simple shapes',
            'phone_case': 'phone case design, protective case, tech aesthetic'
        }
        return product_elements.get(product, 'general merchandise design')

    def _get_complexity_elements(self, complexity: str) -> str:
        """Get complexity-specific prompt elements"""
        complexity_elements = {
            'simple': 'minimalist, clean design, few elements',
            'medium': 'balanced composition, moderate detail',
            'complex': 'intricate design, multiple elements, detailed'
        }
        return complexity_elements.get(complexity, 'balanced composition')

    async def _call_sdxl_api(self, params: Dict) -> bytes:
        """Call SDXL API for image generation"""
        # This would integrate with your existing SDXL setup
        # For now, return a placeholder
        
        # In production, this would call your SDXL API endpoint
        # Example:
        # async with aiohttp.ClientSession() as session:
        #     async with session.post(f"{self.api_endpoint}/generate", 
        #                            json=params, 
        #                            headers={'Authorization': f'Bearer {self.api_key}'}) as response:
        #         if response.status == 200:
        #             return await response.read()
        #         else:
        #             raise Exception(f"SDXL API error: {response.status}")
        
        # For development, create a simple placeholder image
        return self._create_placeholder_image(params['width'], params['height'])

    def _create_placeholder_image(self, width: int, height: int) -> bytes:
        """Create a placeholder image for development"""
        img = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(img)
        
        # Add some placeholder text
        try:
            font = ImageFont.load_default()
            text = "Satirical Art\nPlaceholder"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (width - text_width) // 2
            y = (height - text_height) // 2
            
            draw.text((x, y), text, fill='black', font=font)
        except:
            # Fallback if font doesn't work
            draw.rectangle([50, 50, width-50, height-50], outline='black', width=3)
        
        # Convert to bytes
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='PNG')
        return img_buffer.getvalue()

    def _optimize_for_product(self, image_data: bytes, product: str) -> bytes:
        """Optimize image for specific product"""
        # Load image
        img = Image.open(io.BytesIO(image_data))
        
        # Apply product-specific optimizations
        if product == 'tshirt':
            # Enhance contrast for fabric printing
            img = self._enhance_contrast(img)
        elif product == 'mug':
            # Vibrant colors for ceramic
            img = self._enhance_saturation(img)
        elif product == 'sticker':
            # Increase sharpness for small format
            img = self._enhance_sharpness(img)
        
        # Save optimized image
        output_buffer = io.BytesIO()
        img.save(output_buffer, format='PNG')
        return output_buffer.getvalue()

    def _enhance_contrast(self, img: Image.Image) -> Image.Image:
        """Enhance image contrast"""
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Contrast(img)
        return enhancer.enhance(1.2)

    def _enhance_saturation(self, img: Image.Image) -> Image.Image:
        """Enhance color saturation"""
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Color(img)
        return enhancer.enhance(1.3)

    def _enhance_sharpness(self, img: Image.Image) -> Image.Image:
        """Enhance image sharpness"""
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Sharpness(img)
        return enhancer.enhance(1.1)

    def get_supported_styles(self) -> List[str]:
        """Return list of supported art styles"""
        return list(self.style_templates.keys())

class ChatGPTSatiricalGenerator:
    """ChatGPT/Gemini-based satirical concept generator"""
    
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        self.logger = logging.getLogger(__name__)

    async def generate_satirical_concept(self, opportunity: SatiricalOpportunity) -> Dict:
        """Generate detailed satirical concept using ChatGPT/Gemini"""
        try:
            prompt = self._build_concept_prompt(opportunity)
            
            # This would call ChatGPT/Gemini API
            # For now, return a mock response
            return {
                'enhanced_concept': f"A satirical take on {opportunity.original_topic} showing {opportunity.satirical_angle}",
                'visual_elements': [
                    'exaggerated expressions',
                    'absurd props',
                    'ironic symbolism',
                    'playful colors'
                ],
                'color_suggestions': ['bright red', 'sarcastic yellow', 'ironic blue'],
                'composition_notes': 'Central focal point with supporting absurd elements',
                'caption_enhancements': opportunity.suggested_captions
            }
            
        except Exception as e:
            self.logger.error(f"Error generating satirical concept: {e}")
            raise

    def _build_concept_prompt(self, opportunity: SatiricalOpportunity) -> str:
        """Build prompt for ChatGPT/Gemini"""
        return f"""
        Create a detailed satirical art concept for this topic:
        Original Topic: {opportunity.original_topic}
        Satirical Angle: {opportunity.satirical_angle}
        Target Audience: {opportunity.target_audience}
        Controversy Level: {opportunity.controversy_level}
        
        Provide:
        1. Enhanced visual concept description
        2. Specific visual elements to include
        3. Color palette suggestions
        4. Composition notes
        5. Enhanced caption suggestions
        
        Make it witty, visually striking, and appropriate for merchandise.
        """

class SatiricalArtPipeline:
    """Complete pipeline for satirical art generation"""
    
    def __init__(self, sdxl_endpoint: str, sdxl_key: str, chatgpt_key: str):
        self.trending_monitor = TrendingNewsMonitor()
        self.sdxl_generator = SDXLSatiricalGenerator(sdxl_endpoint, sdxl_key)
        self.concept_generator = ChatGPTSatiricalGenerator(chatgpt_key)
        self.logger = logging.getLogger(__name__)
        
        # Art generation queue for batch processing
        self.generation_queue = asyncio.Queue()
        self.active_generations = {}

    async def initialize(self):
        """Initialize the pipeline"""
        await self.trending_monitor.initialize()

    async def process_trending_opportunities(self) -> List[GeneratedArtwork]:
        """Process current trending opportunities into artworks"""
        try:
            # Get satirical opportunities
            opportunities = await self.trending_monitor.get_satirical_opportunities()
            
            if not opportunities:
                self.logger.info("No satirical opportunities found")
                return []
            
            generated_artworks = []
            
            # Process each opportunity
            for opportunity in opportunities[:5]:  # Limit to top 5 for now
                try:
                    # Generate enhanced concept with ChatGPT/Gemini
                    enhanced_concept = await self.concept_generator.generate_satirical_concept(opportunity)
                    
                    # Create art generation request
                    request = self._create_art_request(opportunity, enhanced_concept)
                    
                    # Generate artwork with SDXL
                    artwork = await self.sdxl_generator.generate_artwork(request)
                    
                    generated_artworks.append(artwork)
                    
                    self.logger.info(f"Generated artwork for: {opportunity.original_topic}")
                    
                except Exception as e:
                    self.logger.error(f"Error processing opportunity {opportunity.original_topic}: {e}")
                    continue
            
            return generated_artworks
            
        except Exception as e:
            self.logger.error(f"Error in trending opportunities processing: {e}")
            return []

    def _create_art_request(self, opportunity: SatiricalOpportunity, enhanced_concept: Dict) -> ArtGenerationRequest:
        """Create art generation request from opportunity and concept"""
        # Determine best art style based on opportunity
        art_style = self._select_art_style(opportunity)
        
        # Determine target product (can be customized)
        target_product = 'tshirt'  # Default, can be changed based on opportunity
        
        # Use suggested colors from enhanced concept
        color_palette = enhanced_concept.get('color_suggestions', ['vibrant', 'bold'])
        
        # Determine complexity based on controversy and virality
        complexity = self._determine_complexity(opportunity)
        
        return ArtGenerationRequest(
            opportunity=opportunity,
            art_style=art_style,
            size=(1024, 1024),  # Default size, can be customized
            color_palette=color_palette,
            complexity=complexity,
            target_product=target_product
        )

    def _select_art_style(self, opportunity: SatiricalOpportunity) -> str:
        """Select appropriate art style based on opportunity"""
        style_mapping = {
            'political_satirists': 'political_cartoon',
            'tech_enthusiasts': 'futuristic_surreal',
            'pop_culture_fans': 'glamorous_absurd',
            'general_satirists': 'whimsical_surreal'
        }
        
        return style_mapping.get(opportunity.target_audience, 'whimsical_surreal')

    def _determine_complexity(self, opportunity: SatiricalOpportunity) -> str:
        """Determine complexity level based on opportunity metrics"""
        if opportunity.controversy_level > 0.7 or opportunity.potential_virality > 0.8:
            return 'complex'
        elif opportunity.controversy_level > 0.4 or opportunity.potential_virality > 0.6:
            return 'medium'
        else:
            return 'simple'

    async def generate_custom_artwork(self, 
                                    original_topic: str, 
                                    satirical_angle: str, 
                                    art_style: str = 'whimsical_surreal',
                                    target_product: str = 'tshirt') -> GeneratedArtwork:
        """Generate custom satirical artwork"""
        try:
            # Create custom opportunity
            opportunity = SatiricalOpportunity(
                original_topic=original_topic,
                satirical_angle=satirical_angle,
                target_audience='custom',
                controversy_level=0.5,
                potential_virality=0.6,
                art_style=art_style,
                suggested_captions=[f"Satirical take on {original_topic}"]
            )
            
            # Generate enhanced concept
            enhanced_concept = await self.concept_generator.generate_satirical_concept(opportunity)
            
            # Create and process request
            request = self._create_art_request(opportunity, enhanced_concept)
            request.target_product = target_product
            
            # Generate artwork
            artwork = await self.sdxl_generator.generate_artwork(request)
            
            return artwork
            
        except Exception as e:
            self.logger.error(f"Error generating custom artwork: {e}")
            raise

    def get_generation_status(self, opportunity_id: str) -> Optional[Dict]:
        """Get status of artwork generation"""
        return self.active_generations.get(opportunity_id)

    async def cleanup(self):
        """Cleanup resources"""
        await self.trending_monitor.cleanup()

# Usage example
async def main():
    # Initialize pipeline (would use real API keys in production)
    pipeline = SatiricalArtPipeline(
        sdxl_endpoint="http://localhost:7860",
        sdxl_key="your_sdxl_key",
        chatgpt_key="your_chatgpt_key"
    )
    
    await pipeline.initialize()
    
    try:
        print("Processing trending opportunities...")
        artworks = await pipeline.process_trending_opportunities()
        
        print(f"Generated {len(artworks)} satirical artworks")
        
        for artwork in artworks:
            print(f"- {artwork.opportunity_id}: {artwork.prompt[:50]}...")
            print(f"  Style: {artwork.art_style}, Size: {len(artwork.image_data)} bytes")
        
        # Test custom generation
        print("\nGenerating custom artwork...")
        custom_artwork = await pipeline.generate_custom_artwork(
            original_topic="AI Taking Over Jobs",
            satirical_angle="AI tries to be a barista and makes coffee with USB cables",
            art_style="futuristic_surreal",
            target_product="mug"
        )
        
        print(f"Custom artwork generated: {custom_artwork.opportunity_id}")
        
    finally:
        await pipeline.cleanup()

if __name__ == "__main__":
    asyncio.run(main())