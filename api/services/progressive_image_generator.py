"""
Progressive Image Generation and Upscaling Workflow
Handles 4500x4500 and 6000x6000 images through base generation → upscale pipeline
"""

import asyncio
import torch
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from pathlib import Path
import time
from PIL import Image
import numpy as np

try:
    from diffusers import StableDiffusionPipeline, StableDiffusionUpscalePipeline
    DIFFUSERS_AVAILABLE = True
except ImportError:
    DIFFUSERS_AVAILABLE = False

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class GenerationConfig:
    """Configuration for progressive image generation"""
    base_resolution: int = 1024  # Start with 1024x1024
    upscale_resolution: int = 4096  # Target 4096x4096 (close to 4500)
    final_dpi: int = 300
    guidance_scale: float = 7.5
    num_inference_steps: int = 50
    strength: float = 0.8  # For img2img upscaling
    
    # Memory optimization
    use_cpu_offload: bool = True
    use_attention_slicing: bool = True
    use_vae_slicing: bool = True
    enable_model_cpu_offload: bool = True
    
    # Quality settings
    upscaler_model: str = "stabilityai/stable-diffusion-x4-upscaler"
    base_model: str = "runwayml/stable-diffusion-v1-5"
    
@dataclass
class ProgressiveImageJob:
    """Represents a progressive image generation job"""
    job_id: str
    campaign_id: str
    prompt: str
    negative_prompt: str = ""
    target_dimensions: Tuple[int, int] = (4500, 5400)
    provider: str = "printify"
    product_type: str = "tshirt"
    
    # Generation state
    base_image_path: Optional[str] = None
    upscaled_image_path: Optional[str] = None
    final_image_path: Optional[str] = None
    
    # Performance tracking
    generation_time: float = 0.0
    upscaling_time: float = 0.0
    total_time: float = 0.0
    memory_peak_mb: float = 0.0
    
    status: str = "pending"  # pending, generating_base, upscaling, completed, failed

class ProgressiveImageGenerator:
    """
    Progressive image generation workflow:
    1. Generate base image at 1024x1024
    2. Upscale to 4096x4096 using AI upscaler
    3. Resize to exact POD specifications (4500x5400, 6000x9000, etc.)
    """
    
    def __init__(self, config: GenerationConfig = None):
        self.config = config or GenerationConfig()
        
        # Model initialization (lazy loading)
        self.base_pipeline = None
        self.upscale_pipeline = None
        self.models_loaded = False
        
        # Memory management
        self.memory_monitor = GPUMemoryTracker()
        
        # Output directories
        self.output_base = Path("generated_images")
        self.output_base.mkdir(exist_ok=True)
        
    async def initialize_models(self):
        """Initialize diffusion models with memory optimization"""
        if not DIFFUSERS_AVAILABLE:
            logger.error("Diffusers library not available")
            return False
            
        try:
            logger.info("Initializing base generation model...")
            
            # Load base model with memory optimization
            self.base_pipeline = StableDiffusionPipeline.from_pretrained(
                self.config.base_model,
                torch_dtype=torch.float16,  # Use half precision
                safety_checker=None,
                requires_safety_checker=False
            )
            
            # Apply memory optimizations
            if self.config.use_attention_slicing:
                self.base_pipeline.enable_attention_slicing()
                
            if self.config.use_vae_slicing:
                self.base_pipeline.enable_vae_slicing()
                
            if self.config.enable_model_cpu_offload:
                self.base_pipeline.enable_model_cpu_offload()
            elif self.config.use_cpu_offload:
                self.base_pipeline = self.base_pipeline.to("cuda")
                
            logger.info("Initializing upscaling model...")
            
            # Load upscaling model
            self.upscale_pipeline = StableDiffusionUpscalePipeline.from_pretrained(
                self.config.upscaler_model,
                torch_dtype=torch.float16,
                safety_checker=None,
                requires_safety_checker=False
            )
            
            # Apply same memory optimizations to upscaler
            if self.config.use_attention_slicing:
                self.upscale_pipeline.enable_attention_slicing()
                
            if self.config.use_vae_slicing:
                self.upscale_pipeline.enable_vae_slicing()
                
            if self.config.enable_model_cpu_offload:
                self.upscale_pipeline.enable_model_cpu_offload()
            elif self.config.use_cpu_offload:
                self.upscale_pipeline = self.upscale_pipeline.to("cuda")
                
            self.models_loaded = True
            logger.info("Models initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            return False
            
    async def generate_progressive_image(self, job: ProgressiveImageJob) -> Dict[str, Any]:
        """
        Generate image using progressive workflow
        
        Returns:
            Dict with generation results and performance metrics
        """
        
        start_time = time.time()
        job.status = "generating_base"
        
        try:
            # Ensure models are loaded
            if not self.models_loaded:
                success = await self.initialize_models()
                if not success:
                    job.status = "failed"
                    return {"error": "Failed to initialize models"}
                    
            # Step 1: Generate base image
            logger.info(f"Generating base image for job {job.job_id}")
            base_result = await self._generate_base_image(job)
            
            if not base_result["success"]:
                job.status = "failed"
                return base_result
                
            job.base_image_path = base_result["image_path"]
            job.generation_time = base_result["generation_time"]
            
            # Step 2: Upscale image
            job.status = "upscaling"
            logger.info(f"Upscaling image for job {job.job_id}")
            upscale_result = await self._upscale_image(job)
            
            if not upscale_result["success"]:
                job.status = "failed"
                return upscale_result
                
            job.upscaled_image_path = upscale_result["image_path"]
            job.upscaling_time = upscale_result["upscaling_time"]
            job.memory_peak_mb = max(
                base_result["memory_peak_mb"],
                upscale_result["memory_peak_mb"]
            )
            
            # Step 3: Resize to exact dimensions
            final_result = await self._resize_to_exact_dimensions(job)
            
            if not final_result["success"]:
                job.status = "failed"
                return final_result
                
            job.final_image_path = final_result["image_path"]
            job.total_time = time.time() - start_time
            job.status = "completed"
            
            logger.info(
                f"Completed progressive generation for job {job.job_id}: "
                f"base={job.generation_time:.1f}s, "
                f"upscale={job.upscaling_time:.1f}s, "
                f"total={job.total_time:.1f}s, "
                f"peak_memory={job.memory_peak_mb:.1f}MB"
            )
            
            return {
                "success": True,
                "job_id": job.job_id,
                "final_image_path": job.final_image_path,
                "performance": {
                    "generation_time": job.generation_time,
                    "upscaling_time": job.upscaling_time,
                    "total_time": job.total_time,
                    "memory_peak_mb": job.memory_peak_mb
                }
            }
            
        except Exception as e:
            logger.error(f"Progressive generation failed for job {job.job_id}: {e}")
            job.status = "failed"
            return {"error": str(e)}
            
    async def _generate_base_image(self, job: ProgressiveImageJob) -> Dict[str, Any]:
        """Generate base image at lower resolution"""
        
        start_time = time.time()
        self.memory_monitor.start_tracking()
        
        try:
            # Create enhanced prompt for satirical content
            enhanced_prompt = self._enhance_prompt_for_satire(job.prompt, job.target_dimensions)
            
            # Generate base image
            image = self.base_pipeline(
                prompt=enhanced_prompt,
                negative_prompt=job.negative_prompt,
                width=self.config.base_resolution,
                height=self.config.base_resolution,
                num_inference_steps=self.config.num_inference_steps,
                guidance_scale=self.config.guidance_scale
            ).images[0]
            
            # Save base image
            base_path = self.output_base / f"{job.job_id}_base.png"
            image.save(base_path, optimize=True)
            
            generation_time = time.time() - start_time
            memory_stats = self.memory_monitor.get_stats()
            
            logger.info(
                f"Generated base image {self.config.base_resolution}x{self.config.base_resolution} "
                f"in {generation_time:.1f}s, memory peak: {memory_stats['peak_mb']:.1f}MB"
            )
            
            return {
                "success": True,
                "image_path": str(base_path),
                "generation_time": generation_time,
                "memory_peak_mb": memory_stats["peak_mb"]
            }
            
        except Exception as e:
            logger.error(f"Base image generation failed: {e}")
            return {"success": False, "error": str(e)}
            
    async def _upscale_image(self, job: ProgressiveImageJob) -> Dict[str, Any]:
        """Upscale image using AI upscaler"""
        
        start_time = time.time()
        self.memory_monitor.start_tracking()
        
        try:
            # Load base image
            base_image = Image.open(job.base_image_path)
            
            # Prepare upscaling prompt
            upscale_prompt = f"high quality, detailed, {job.prompt}"
            
            # Upscale image
            upscaled_image = self.upscale_pipeline(
                prompt=upscale_prompt,
                image=base_image,
                num_inference_steps=self.config.num_inference_steps,
                guidance_scale=self.config.guidance_scale,
                strength=self.config.strength
            ).images[0]
            
            # Save upscaled image
            upscale_path = self.output_base / f"{job.job_id}_upscaled.png"
            upscaled_image.save(upscale_path, optimize=True)
            
            upscaling_time = time.time() - start_time
            memory_stats = self.memory_monitor.get_stats()
            
            logger.info(
                f"Upscaled image to {upscaled_image.size[0]}x{upscaled_image.size[1]} "
                f"in {upscaling_time:.1f}s, memory peak: {memory_stats['peak_mb']:.1f}MB"
            )
            
            return {
                "success": True,
                "image_path": str(upscale_path),
                "upscaling_time": upscaling_time,
                "memory_peak_mb": memory_stats["peak_mb"]
            }
            
        except Exception as e:
            logger.error(f"Image upscaling failed: {e}")
            return {"success": False, "error": str(e)}
            
    async def _resize_to_exact_dimensions(self, job: ProgressiveImageJob) -> Dict[str, Any]:
        """Resize to exact POD provider dimensions"""
        
        try:
            # Load upscaled image
            upscaled_image = Image.open(job.upscaled_image_path)
            
            # Get target dimensions
            target_width, target_height = job.target_dimensions
            
            # Use high-quality resampling
            final_image = upscaled_image.resize(
                (target_width, target_height),
                Image.LANCZOS
            )
            
            # Apply POD-specific optimizations
            final_image = self._optimize_for_pod_provider(
                final_image, job.provider, job.product_type
            )
            
            # Save final image with proper DPI
            final_path = self.output_base / f"{job.job_id}_final_{target_width}x{target_height}.png"
            final_image.save(
                final_path,
                'PNG',
                dpi=(self.config.final_dpi, self.config.final_dpi),
                optimize=True
            )
            
            logger.info(
                f"Resized to exact dimensions {target_width}x{target_height} "
                f"@ {self.config.final_dpi} DPI"
            )
            
            return {
                "success": True,
                "image_path": str(final_path)
            }
            
        except Exception as e:
            logger.error(f"Final resize failed: {e}")
            return {"success": False, "error": str(e)}
            
    def _enhance_prompt_for_satire(self, base_prompt: str, dimensions: Tuple[int, int]) -> str:
        """Enhance prompt for satirical content generation"""
        
        # Add satirical elements based on trending topics
        satirical_elements = [
            "satirical humor",
            "clever visual pun",
            "meme style",
            "bold typography",
            "pop culture reference",
            "ironic twist"
        ]
        
        # Add quality and style modifiers
        quality_modifiers = [
            "high quality",
            "detailed",
            "professional",
            "print ready",
            "300 dpi quality"
        ]
        
        # Combine prompts
        enhanced_prompt = f"{base_prompt}, {', '.join(satirical_elements)}, {', '.join(quality_modifiers)}"
        
        return enhanced_prompt
        
    def _optimize_for_pod_provider(self, image: Image.Image, provider: str, product_type: str) -> Image.Image:
        """Apply POD provider specific optimizations"""
        
        # Convert to RGB if needed (remove alpha channel)
        if image.mode == 'RGBA':
            # Create white background
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[-1])
            image = background
            
        # Provider-specific adjustments
        if provider == "printify":
            # Printify specific optimizations
            image = self._adjust_for_printify(image, product_type)
        elif provider == "printful":
            # Printful specific optimizations
            image = self._adjust_for_printful(image, product_type)
        elif provider == "gelato":
            # Gelato specific optimizations
            image = self._adjust_for_gelato(image, product_type)
            
        return image
        
    def _adjust_for_printify(self, image: Image.Image, product_type: str) -> Image.Image:
        """Adjust image for Printify specifications"""
        # Add any Printify-specific adjustments here
        return image
        
    def _adjust_for_printful(self, image: Image.Image, product_type: str) -> Image.Image:
        """Adjust image for Printful specifications"""
        # Add any Printful-specific adjustments here
        return image
        
    def _adjust_for_gelato(self, image: Image.Image, product_type: str) -> Image.Image:
        """Adjust image for Gelato specifications"""
        # Add any Gelato-specific adjustments here
        return image
        
    def cleanup_models(self):
        """Cleanup models to free GPU memory"""
        if self.base_pipeline:
            del self.base_pipeline
            self.base_pipeline = None
            
        if self.upscale_pipeline:
            del self.upscale_pipeline
            self.upscale_pipeline = None
            
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            
        self.models_loaded = False
        logger.info("Models cleaned up")

class GPUMemoryTracker:
    """Simple GPU memory tracker"""
    
    def __init__(self):
        self.start_memory = 0
        self.peak_memory = 0
        
    def start_tracking(self):
        """Start memory tracking"""
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
            self.start_memory = torch.cuda.memory_allocated() / (1024 * 1024)
            self.peak_memory = self.start_memory
            
    def get_stats(self) -> Dict[str, float]:
        """Get memory statistics"""
        if torch.cuda.is_available():
            current = torch.cuda.memory_allocated() / (1024 * 1024)
            peak = torch.cuda.max_memory_allocated() / (1024 * 1024)
            return {
                "current_mb": current,
                "peak_mb": peak,
                "start_mb": self.start_memory
            }
        return {"current_mb": 0, "peak_mb": 0, "start_mb": 0}

# Example usage and testing
async def test_progressive_generation():
    """Test the progressive image generation workflow"""
    
    # Create generator
    config = GenerationConfig(
        base_resolution=1024,
        num_inference_steps=20,  # Fewer steps for testing
        guidance_scale=7.5
    )
    
    generator = ProgressiveImageGenerator(config)
    
    # Test job
    job = ProgressiveImageJob(
        job_id="test_job_001",
        campaign_id="christmas_campaign",
        prompt="funny christmas cat wearing santa hat, satirical humor, meme style",
        negative_prompt="blurry, low quality, distorted",
        target_dimensions=(4500, 5400),
        provider="printify",
        product_type="tshirt"
    )
    
    print("Testing progressive image generation...")
    print(f"Target: {job.target_dimensions[0]}x{job.target_dimensions[1]} @ 300 DPI")
    
    # Generate image
    result = await generator.generate_progressive_image(job)
    
    if result["success"]:
        print(f"✓ Generation successful!")
        print(f"  Final image: {result['final_image_path']}")
        print(f"  Total time: {result['performance']['total_time']:.1f}s")
        print(f"  Memory peak: {result['performance']['memory_peak_mb']:.1f}MB")
    else:
        print(f"✗ Generation failed: {result.get('error', 'Unknown error')}")
        
    # Cleanup
    generator.cleanup_models()
    
    return result

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run test
    asyncio.run(test_progressive_generation())