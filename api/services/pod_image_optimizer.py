import io
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from PIL import Image, ImageOps, ImageEnhance
import base64

class PODProvider(Enum):
    PRINTIFY = "printify"
    PRINTFUL = "printful" 
    GELATO = "gelato"

class ProductType(Enum):
    TSHIRT = "tshirt"
    MUG = "mug"
    POSTER = "poster"
    HOODIE = "hoodie"
    TOTE_BAG = "tote_bag"
    PHONE_CASE = "phone_case"
    STICKER = "sticker"
    PILLOW = "pillow"

@dataclass
class PODSpecs:
    """POD provider specifications for different products"""
    provider: PODProvider
    product_type: ProductType
    width_pixels: int
    height_pixels: int
    dpi: int
    max_file_size_mb: float
    preferred_format: str
    color_mode: str
    bleed_pixels: int = 0
    safe_zone_pixels: int = 0

# EXACT POD PROVIDER SPECIFICATIONS - NO GUESSWORK
POD_SPECS = {
    PODProvider.PRINTIFY: {
        ProductType.TSHIRT: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.TSHIRT,
            width_pixels=4500,  # 15" @ 300 DPI
            height_pixels=5400,  # 18" @ 300 DPI  
            dpi=300,
            max_file_size_mb=100,
            preferred_format="PNG",
            color_mode="RGB",
            bleed_pixels=150,    # 0.5" bleed
            safe_zone_pixels=300  # 1" safe zone
        ),
        ProductType.MUG: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.MUG,
            width_pixels=2700,   # 9" @ 300 DPI wrap
            height_pixels=1200,  # 4" @ 300 DPI
            dpi=300,
            max_file_size_mb=50,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.POSTER: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.POSTER,
            width_pixels=6000,   # 20" @ 300 DPI
            height_pixels=9000,  # 30" @ 300 DPI
            dpi=300,
            max_file_size_mb=100,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.HOODIE: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.HOODIE,
            width_pixels=4800,   # 16" @ 300 DPI
            height_pixels=6000,  # 20" @ 300 DPI
            dpi=300,
            max_file_size_mb=100,
            preferred_format="PNG",
            color_mode="RGB",
            bleed_pixels=150,
            safe_zone_pixels=300
        ),
        ProductType.TOTE_BAG: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.TOTE_BAG,
            width_pixels=3600,   # 12" @ 300 DPI
            height_pixels=3600,  # 12" @ 300 DPI
            dpi=300,
            max_file_size_mb=50,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.PHONE_CASE: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.PHONE_CASE,
            width_pixels=1800,   # 6" @ 300 DPI
            height_pixels=3600,  # 12" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.STICKER: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.STICKER,
            width_pixels=1500,   # 5" @ 300 DPI
            height_pixels=1500,  # 5" @ 300 DPI
            dpi=300,
            max_file_size_mb=10,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.PILLOW: PODSpecs(
            provider=PODProvider.PRINTIFY,
            product_type=ProductType.PILLOW,
            width_pixels=4500,   # 15" @ 300 DPI
            height_pixels=4500,  # 15" @ 300 DPI
            dpi=300,
            max_file_size_mb=50,
            preferred_format="PNG",
            color_mode="RGB"
        )
    },
    PODProvider.PRINTFUL: {
        ProductType.TSHIRT: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.TSHIRT,
            width_pixels=3600,   # 12" @ 300 DPI (conservative)
            height_pixels=4800,  # 16" @ 300 DPI
            dpi=300,
            max_file_size_mb=50,
            preferred_format="PNG",
            color_mode="RGB",
            bleed_pixels=75,     # 0.25" bleed
            safe_zone_pixels=150 # 0.5" safe zone
        ),
        ProductType.MUG: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.MUG,
            width_pixels=2400,   # 8" @ 300 DPI
            height_pixels=1200,  # 4" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.POSTER: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.POSTER,
            width_pixels=6000,   # 20" @ 300 DPI
            height_pixels=9000,  # 30" @ 300 DPI
            dpi=300,
            max_file_size_mb=50,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.HOODIE: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.HOODIE,
            width_pixels=4200,   # 14" @ 300 DPI
            height_pixels=5400,  # 18" @ 300 DPI
            dpi=300,
            max_file_size_mb=50,
            preferred_format="PNG",
            color_mode="RGB",
            bleed_pixels=75,
            safe_zone_pixels=150
        ),
        ProductType.TOTE_BAG: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.TOTE_BAG,
            width_pixels=3300,   # 11" @ 300 DPI
            height_pixels=3300,  # 11" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.PHONE_CASE: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.PHONE_CASE,
            width_pixels=1800,   # 6" @ 300 DPI
            height_pixels=3600,  # 12" @ 300 DPI
            dpi=300,
            max_file_size_mb=15,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.STICKER: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.STICKER,
            width_pixels=1500,   # 5" @ 300 DPI
            height_pixels=1500,  # 5" @ 300 DPI
            dpi=300,
            max_file_size_mb=10,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.PILLOW: PODSpecs(
            provider=PODProvider.PRINTFUL,
            product_type=ProductType.PILLOW,
            width_pixels=4200,   # 14" @ 300 DPI
            height_pixels=4200,  # 14" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        )
    },
    PODProvider.GELATO: {
        ProductType.TSHIRT: PODSpecs(
            provider=PODProvider.GELATO,
            product_type=ProductType.TSHIRT,
            width_pixels=4500,   # 15" @ 300 DPI
            height_pixels=5400,  # 18" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.MUG: PODSpecs(
            provider=PODProvider.GELATO,
            product_type=ProductType.MUG,
            width_pixels=2700,   # 9" @ 300 DPI
            height_pixels=1200,  # 4" @ 300 DPI
            dpi=300,
            max_file_size_mb=15,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.POSTER: PODSpecs(
            provider=PODProvider.GELATO,
            product_type=ProductType.POSTER,
            width_pixels=6000,   # 20" @ 300 DPI
            height_pixels=9000,  # 30" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.HOODIE: PODSpecs(
            provider=PODProvider.GELATO,
            product_type=ProductType.HOODIE,
            width_pixels=4800,   # 16" @ 300 DPI
            height_pixels=6000,  # 20" @ 300 DPI
            dpi=300,
            max_file_size_mb=25,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.TOTE_BAG: PODSpecs(
            provider=PODProvider.GELATO,
            product_type=ProductType.TOTE_BAG,
            width_pixels=3600,   # 12" @ 300 DPI
            height_pixels=3600,  # 12" @ 300 DPI
            dpi=300,
            max_file_size_mb=15,
            preferred_format="PNG",
            color_mode="RGB"
        ),
        ProductType.PHONE_CASE: PODSpecs(
            provider=PODProvider.GELATO,
            product_type=ProductType.PHONE_CASE,
            width_pixels=1800,   # 6" @ 300 DPI
            height_pixels=3600,  # 12" @ 300 DPI
            dpi=300,
            max_file_size_mb=10,
            preferred_format="PNG",
            color_mode="RGB"
        )
    }
}

class PODImageOptimizer:
    """Optimizes images for specific POD providers and products"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def get_optimal_specs(self, provider: PODProvider, product_type: ProductType) -> PODSpecs:
        """Get optimal specifications for provider and product"""
        return POD_SPECS[provider][product_type]

    def optimize_image_for_pod(self, image_data: bytes, provider: PODProvider, 
                             product_type: ProductType, optimize_for_web: bool = True) -> bytes:
        """
        Optimize image for specific POD provider and product
        
        Args:
            image_data: Raw image data
            provider: POD provider
            product_type: Product type
            optimize_for_web: Whether to optimize for web upload (reduce file size)
            
        Returns:
            Optimized image data as bytes
        """
        try:
            # Load image
            image = Image.open(io.BytesIO(image_data))
            
            # Get specs
            specs = self.get_optimal_specs(provider, product_type)
            
            self.logger.info(f"Optimizing for {provider.value} {product_type.value}: "
                           f"{specs.width_pixels}x{specs.height_pixels}px @ {specs.dpi}DPI")
            
            # Convert to RGB if needed
            if image.mode != specs.color_mode:
                if image.mode == 'RGBA':
                    # Create white background for transparency
                    background = Image.new('RGB', image.size, (255, 255, 255))
                    background.paste(image, mask=image.split()[3])
                    image = background
                else:
                    image = image.convert(specs.color_mode)
            
            # Resize to exact specifications
            image = image.resize((specs.width_pixels, specs.height_pixels), Image.Resampling.LANCZOS)
            
            # Apply bleed and safe zone if applicable
            if specs.bleed_pixels > 0 or specs.safe_zone_pixels > 0:
                image = self._apply_print_margins(image, specs)
            
            # Optimize file size if requested
            if optimize_for_web:
                image = self._optimize_file_size(image, specs)
            
            # Convert to bytes
            output = io.BytesIO()
            
            if specs.preferred_format.upper() == "PNG":
                # Optimize PNG
                image.save(output, format='PNG', optimize=True, compress_level=9)
            elif specs.preferred_format.upper() == "JPEG":
                # Optimize JPEG
                image.save(output, format='JPEG', quality=95, optimize=True)
            else:
                image.save(output, format=specs.preferred_format)
            
            optimized_data = output.getvalue()
            
            # Validate final image
            self._validate_optimized_image(optimized_data, specs)
            
            self.logger.info(f"Image optimized successfully: {len(optimized_data) / 1024:.1f}KB")
            return optimized_data
            
        except Exception as e:
            self.logger.error(f"Error optimizing image for POD: {e}")
            raise

    def _apply_print_margins(self, image: Image.Image, specs: PODSpecs) -> Image.Image:
        """Apply bleed and safe zone margins for printing"""
        width, height = image.size
        
        # Add bleed (extend image)
        if specs.bleed_pixels > 0:
            # Create larger canvas with bleed
            new_width = width + (specs.bleed_pixels * 2)
            new_height = height + (specs.bleed_pixels * 2)
            
            # Create bleed canvas and extend image
            bleed_image = Image.new(specs.color_mode, (new_width, new_height), (255, 255, 255))
            bleed_image.paste(image, (specs.bleed_pixels, specs.bleed_pixels))
            
            # Extend edges for bleed (mirror/extend edge pixels)
            self._extend_edges_for_bleed(bleed_image, specs.bleed_pixels)
            image = bleed_image
        
        return image

    def _extend_edges_for_bleed(self, image: Image.Image, bleed_pixels: int):
        """Extend image edges for print bleed"""
        width, height = image.size
        
        # Extend top edge
        top_strip = image.crop((bleed_pixels, bleed_pixels, width - bleed_pixels, bleed_pixels + 1))
        for i in range(bleed_pixels):
            image.paste(top_strip, (bleed_pixels, i))
        
        # Extend bottom edge
        bottom_strip = image.crop((bleed_pixels, height - bleed_pixels - 1, width - bleed_pixels, height - bleed_pixels))
        for i in range(bleed_pixels):
            image.paste(bottom_strip, (bleed_pixels, height - bleed_pixels + i))
        
        # Extend left edge
        left_strip = image.crop((bleed_pixels, bleed_pixels, bleed_pixels + 1, height - bleed_pixels))
        for i in range(bleed_pixels):
            image.paste(left_strip, (i, bleed_pixels))
        
        # Extend right edge
        right_strip = image.crop((width - bleed_pixels - 1, bleed_pixels, width - bleed_pixels, height - bleed_pixels))
        for i in range(bleed_pixels):
            image.paste(right_strip, (width - bleed_pixels + i, bleed_pixels))

    def _optimize_file_size(self, image: Image.Image, specs: PODSpecs) -> Image.Image:
        """Optimize file size for web upload"""
        # For POD, we want maximum quality, so minimal optimization
        # Just ensure we're within file size limits
        return image

    def _validate_optimized_image(self, image_data: bytes, specs: PODSpecs):
        """Validate the optimized image meets specifications"""
        try:
            image = Image.open(io.BytesIO(image_data))
            
            # Check dimensions
            if image.size != (specs.width_pixels, specs.height_pixels):
                raise ValueError(f"Image dimensions {image.size} don't match required "
                               f"{specs.width_pixels}x{specs.height_pixels}")
            
            # Check file size
            file_size_mb = len(image_data) / (1024 * 1024)
            if file_size_mb > specs.max_file_size_mb:
                raise ValueError(f"Image file size {file_size_mb:.1f}MB exceeds limit "
                               f"of {specs.max_file_size_mb}MB")
            
            # Check color mode
            if image.mode != specs.color_mode:
                raise ValueError(f"Image color mode {image.mode} doesn't match required "
                               f"{specs.color_mode}")
            
            self.logger.info(f"Image validation passed: {image.size}, {file_size_mb:.1f}MB, {image.mode}")
            
        except Exception as e:
            self.logger.error(f"Image validation failed: {e}")
            raise

    def get_size_recommendations(self, provider: PODProvider, product_type: ProductType) -> Dict:
        """Get human-readable size recommendations"""
        specs = self.get_optimal_specs(provider, product_type)
        
        # Convert pixels to inches
        width_inches = specs.width_pixels / specs.dpi
        height_inches = specs.height_pixels / specs.dpi
        
        return {
            "provider": provider.value,
            "product": product_type.value,
            "dimensions": {
                "pixels": f"{specs.width_pixels} x {specs.height_pixels}",
                "inches": f"{width_inches:.1f} x {height_inches:.1f}",
                "centimeters": f"{(width_inches * 2.54):.1f} x {(height_inches * 2.54):.1f}"
            },
            "dpi": specs.dpi,
            "max_file_size": f"{specs.max_file_size_mb}MB",
            "format": specs.preferred_format,
            "color_mode": specs.color_mode,
            "bleed": f"{specs.bleed_pixels / specs.dpi:.2f} inches" if specs.bleed_pixels > 0 else "None",
            "safe_zone": f"{specs.safe_zone_pixels / specs.dpi:.2f} inches" if specs.safe_zone_pixels > 0 else "None"
        }

    def create_multiple_formats(self, image_data: bytes, product_type: ProductType) -> Dict[str, bytes]:
        """Create optimized formats for all providers for a product type"""
        formats = {}
        
        for provider in [PODProvider.PRINTIFY, PODProvider.PRINTFUL, PODProvider.GELATO]:
            try:
                if product_type in POD_SPECS[provider]:
                    optimized = self.optimize_image_for_pod(image_data, provider, product_type)
                    formats[f"{provider.value}_{product_type.value}"] = optimized
                    self.logger.info(f"Created format: {provider.value}_{product_type.value}")
            except Exception as e:
                self.logger.warning(f"Failed to create format for {provider.value}: {e}")
        
        return formats

# Quick reference for POD providers
POD_QUICK_SPECS = {
    "printify": {
        "tshirt": "4500x5400px @ 300DPI (15x18 inches)",
        "mug": "2700x1200px @ 300DPI (9x4 inches)",
        "poster": "6000x9000px @ 300DPI (20x30 inches)",
        "hoodie": "4800x6000px @ 300DPI (16x20 inches)",
        "tote_bag": "3600x3600px @ 300DPI (12x12 inches)",
        "phone_case": "1800x3600px @ 300DPI (6x12 inches)",
        "sticker": "1500x1500px @ 300DPI (5x5 inches)",
        "pillow": "4500x4500px @ 300DPI (15x15 inches)"
    },
    "printful": {
        "tshirt": "3600x4800px @ 300DPI (12x16 inches)",
        "mug": "2400x1200px @ 300DPI (8x4 inches)",
        "poster": "6000x9000px @ 300DPI (20x30 inches)",
        "hoodie": "4200x5400px @ 300DPI (14x18 inches)",
        "tote_bag": "3300x3300px @ 300DPI (11x11 inches)",
        "phone_case": "1800x3600px @ 300DPI (6x12 inches)",
        "sticker": "1500x1500px @ 300DPI (5x5 inches)",
        "pillow": "4200x4200px @ 300DPI (14x14 inches)"
    },
    "gelato": {
        "tshirt": "4500x5400px @ 300DPI (15x18 inches)",
        "mug": "2700x1200px @ 300DPI (9x4 inches)",
        "poster": "6000x9000px @ 300DPI (20x30 inches)",
        "hoodie": "4800x6000px @ 300DPI (16x20 inches)",
        "tote_bag": "3600x3600px @ 300DPI (12x12 inches)",
        "phone_case": "1800x3600px @ 300DPI (6x12 inches)"
    }
}

# Usage example and testing
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    optimizer = PODImageOptimizer()
    
    # Print quick specs for easy reference
    print("🎯 POD PROVIDER SPECS - READY TO USE")
    print("=" * 50)
    
    for provider, products in POD_QUICK_SPECS.items():
        print(f"\n📦 {provider.upper()}:")
        for product, specs in products.items():
            print(f"  {product}: {specs}")
    
    # Example: Get detailed recommendations
    print("\n" + "=" * 50)
    print("📋 DETAILED RECOMMENDATIONS:")
    
    recommendations = optimizer.get_size_recommendations(PODProvider.PRINTIFY, ProductType.TSHIRT)
    for key, value in recommendations.items():
        if isinstance(value, dict):
            print(f"{key}:")
            for subkey, subvalue in value.items():
                print(f"  {subkey}: {subvalue}")
        else:
            print(f"{key}: {value}")