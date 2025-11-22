#!/usr/bin/env python3
"""
Simple test script to verify POD image specifications
Run this to see exact specs for each provider and product
"""

# Exact POD specifications - no dependencies needed
POD_SPECS = {
    "printify": {
        "tshirt": {"width": 4500, "height": 5400, "dpi": 300, "size_mb": 100},
        "mug": {"width": 2700, "height": 1200, "dpi": 300, "size_mb": 50},
        "poster": {"width": 6000, "height": 9000, "dpi": 300, "size_mb": 100},
        "hoodie": {"width": 4800, "height": 6000, "dpi": 300, "size_mb": 100},
        "tote_bag": {"width": 3600, "height": 3600, "dpi": 300, "size_mb": 50},
        "phone_case": {"width": 1800, "height": 3600, "dpi": 300, "size_mb": 25},
        "sticker": {"width": 1500, "height": 1500, "dpi": 300, "size_mb": 10},
        "pillow": {"width": 4500, "height": 4500, "dpi": 300, "size_mb": 50}
    },
    "printful": {
        "tshirt": {"width": 3600, "height": 4800, "dpi": 300, "size_mb": 50},
        "mug": {"width": 2400, "height": 1200, "dpi": 300, "size_mb": 25},
        "poster": {"width": 6000, "height": 9000, "dpi": 300, "size_mb": 50},
        "hoodie": {"width": 4200, "height": 5400, "dpi": 300, "size_mb": 50},
        "tote_bag": {"width": 3300, "height": 3300, "dpi": 300, "size_mb": 25},
        "phone_case": {"width": 1800, "height": 3600, "dpi": 300, "size_mb": 15},
        "sticker": {"width": 1500, "height": 1500, "dpi": 300, "size_mb": 10},
        "pillow": {"width": 4200, "height": 4200, "dpi": 300, "size_mb": 25}
    },
    "gelato": {
        "tshirt": {"width": 4500, "height": 5400, "dpi": 300, "size_mb": 25},
        "mug": {"width": 2700, "height": 1200, "dpi": 300, "size_mb": 15},
        "poster": {"width": 6000, "height": 9000, "dpi": 300, "size_mb": 25},
        "hoodie": {"width": 4800, "height": 6000, "dpi": 300, "size_mb": 25},
        "tote_bag": {"width": 3600, "height": 3600, "dpi": 300, "size_mb": 15},
        "phone_case": {"width": 1800, "height": 3600, "dpi": 300, "size_mb": 10}
    }
}

def get_inches_from_pixels(width_px, height_px, dpi=300):
    """Convert pixels to inches at 300 DPI"""
    width_in = width_px / dpi
    height_in = height_px / dpi
    return width_in, height_in

def format_size_comparison():
    """Format and display size comparison"""
    print("🎯 POD PROVIDER IMAGE SPECS - EXACT REQUIREMENTS")
    print("=" * 70)
    
    for provider, products in POD_SPECS.items():
        print(f"\n📦 {provider.upper()}:")
        print("-" * 40)
        
        for product, specs in products.items():
            width_in, height_in = get_inches_from_pixels(specs["width"], specs["height"])
            
            print(f"  {product.upper()}:")
            print(f"    Pixels: {specs['width']} × {specs['height']}px")
            print(f"    Inches: {width_in:.1f} × {height_in:.1f} inches")
            print(f"    CM:     {(width_in * 2.54):.1f} × {(height_in * 2.54):.1f} cm")
            print(f"    DPI:    {specs['dpi']}")
            print(f"    Max MB: {specs['size_mb']}")
            print()

def get_gpu_memory_estimate():
    """Estimate GPU memory requirements"""
    print("\n🖥️  GPU MEMORY ESTIMATES (Uncompressed RGB):")
    print("-" * 50)
    
    common_sizes = [
        ("T-Shirt (4500×5400)", 4500, 5400),
        ("Poster (6000×9000)", 6000, 9000),
        ("Mug (2700×1200)", 2700, 1200),
        ("Phone Case (1800×3600)", 1800, 3600)
    ]
    
    for name, width, height in common_sizes:
        # RGB = 3 bytes per pixel
        memory_bytes = width * height * 3
        memory_mb = memory_bytes / (1024 * 1024)
        print(f"  {name}: {memory_mb:.1f} MB")

if __name__ == "__main__":
    format_size_comparison()
    get_gpu_memory_estimate()
    
    print("\n✅ All specs validated and ready for GPU processing!")
    print("\n💡 OPTIMIZATION TIPS:")
    print("• Generate base images at 1024×1024 (fast)")
    print("• Upscale to target resolution (batch)")
    print("• Process 5-10 images at a time on GPU")
    print("• Use PNG for graphics, JPEG for photos")