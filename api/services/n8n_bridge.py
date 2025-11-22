import asyncio
import json
import logging
import requests
import time
from datetime import datetime
from typing import Dict, Any, Optional
import nats
from nats.aio.client import Client as NATSClient
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class N8NWebhookPayload:
    """Standardized payload for n8n webhooks"""
    event_type: str
    source: str
    timestamp: str
    data: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type,
            "source": self.source,
            "timestamp": self.timestamp,
            "data": self.data
        }

class N8NBridge:
    """Bridge between NATS and n8n for visual workflow automation"""
    
    def __init__(self, n8n_base_url: str = "http://localhost:5678", nats_url: str = "nats://localhost:4222"):
        self.n8n_base_url = n8n_base_url
        self.nats_url = nats_url
        self.nc: Optional[NATSClient] = None
        self.gpu_status = {}  # Track GPU status for health checks
        self.active_jobs = {}  # Track active jobs
        
        # n8n webhook endpoints (you'll configure these in n8n)
        self.webhook_endpoints = {
            "gpu_idle": "/webhook/gpu-idle",
            "job_completed": "/webhook/job-completed", 
            "image_graded": "/webhook/image-graded",
            "content_published": "/webhook/content-published",
            "error_alert": "/webhook/error-alert",
            "batch_ready": "/webhook/batch-ready",
            "lora_training_complete": "/webhook/lora-training-complete",
            "person_grading_needed": "/webhook/person-grading-needed",
            "nft_minted": "/webhook/nft-minted",
            "nft_listed": "/webhook/nft-listed",
            "nft_sold": "/webhook/nft-sold",
            "auction_ending": "/webhook/auction-ending",
            "fraud_detected": "/webhook/fraud-detected",
            # POD Integration Events
            "pod_campaign_started": "/webhook/pod-campaign-started",
            "pod_design_ready": "/webhook/pod-design-ready", 
            "pod_product_published": "/webhook/pod-product-published",
            "pod_product_failed": "/webhook/pod-product-failed",
            "pod_campaign_completed": "/webhook/pod-campaign-completed",
            "pod_analytics_daily": "/webhook/pod-analytics-daily"
        }
        
    async def connect_to_nats(self):
        """Connect to NATS server"""
        try:
            self.nc = await nats.connect(self.nats_url)
            logger.info("N8N Bridge connected to NATS")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to NATS: {e}")
            return False
    
    async def send_to_n8n(self, webhook_path: str, payload: Dict[str, Any]) -> bool:
        """Send data to n8n webhook"""
        try:
            url = f"{self.n8n_base_url}{webhook_path}"
            
            response = requests.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"Successfully sent to n8n webhook {webhook_path}")
                return True
            else:
                logger.error(f"n8n webhook returned status {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending to n8n webhook {webhook_path}: {e}")
            return False
    
    async def handle_gpu_idle_alert(self, msg):
        """Handle GPU idle alerts and send to n8n"""
        try:
            data = json.loads(msg.data.decode())
            
            # Create n8n payload
            payload = N8NWebhookPayload(
                event_type="gpu_idle",
                source="gpu_monitor",
                timestamp=datetime.now().isoformat(),
                data={
                    "gpu_id": data.get("gpu_id"),
                    "gpu_name": data.get("gpu_name"),
                    "message": data.get("message"),
                    "urgency": "immediate",
                    "suggested_action": "assign_work"
                }
            )
            
            # Send to n8n for workflow processing
            await self.send_to_n8n(self.webhook_endpoints["gpu_idle"], payload.to_dict())
            
            # Also send to a general monitoring workflow
            await self.send_to_n8n("/webhook/monitoring", payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling GPU idle alert: {e}")
    
    async def handle_job_completion(self, msg):
        """Handle job completion events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="job_completed",
                source="scheduler",
                timestamp=datetime.now().isoformat(),
                data={
                    "job_id": data.get("job_id"),
                    "channel_id": data.get("channel_id"),
                    "gpu_id": data.get("gpu_id"),
                    "images_generated": data.get("images_generated", 0),
                    "duration_minutes": data.get("duration_minutes"),
                    "next_action": "grade_images"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["job_completed"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling job completion: {e}")
    
    async def handle_image_graded(self, msg):
        """Handle image grading completion"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="image_graded",
                source="grading_system",
                timestamp=datetime.now().isoformat(),
                data={
                    "image_id": data.get("image_id"),
                    "channel_id": data.get("channel_id"),
                    "quality_score": data.get("quality_score"),
                    "adult_content_score": data.get("adult_content_score"),
                    "distortion_score": data.get("distortion_score"),
                    "attraction_score": data.get("attraction_score"),
                    "overall_grade": data.get("overall_grade"),
                    "content_rating": data.get("content_rating"),
                    "next_action": "route_to_platform"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["image_graded"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling image graded event: {e}")
    
    async def handle_batch_ready(self, msg):
        """Handle batch ready for publishing"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="batch_ready",
                source="batch_processor",
                timestamp=datetime.now().isoformat(),
                data={
                    "batch_id": data.get("batch_id"),
                    "channel_id": data.get("channel_id"),
                    "total_images": data.get("total_images"),
                    "approved_images": data.get("approved_images"),
                    "platforms": data.get("platforms", []),
                    "next_action": "publish_to_platforms"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["batch_ready"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling batch ready event: {e}")
    
    async def handle_lora_training_complete(self, msg):
        """Handle LoRA training completion"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="lora_training_complete",
                source="lora_training_station",
                timestamp=datetime.now().isoformat(),
                data={
                    "session_id": data.get("session_id"),
                    "model_path": data.get("model_path"),
                    "training_images": data.get("training_images"),
                    "person_graded": data.get("person_graded"),
                    "average_rating": data.get("average_rating"),
                    "status": data.get("status", "completed"),
                    "next_action": "deploy_model"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["lora_training_complete"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling LoRA training complete: {e}")
    
    async def handle_person_grading_needed(self, msg):
        """Handle request for person grading"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="person_grading_needed",
                source="lora_training_station",
                timestamp=datetime.now().isoformat(),
                data={
                    "session_id": data.get("session_id"),
                    "images_count": data.get("images_count"),
                    "grading_url": data.get("grading_url", "http://localhost:8080"),
                    "priority": data.get("priority", "normal"),
                    "next_action": "human_validation"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["person_grading_needed"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling person grading needed: {e}")
    
    async def handle_nft_minted(self, msg):
        """Handle NFT minting completion"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="nft_minted",
                source="nft_marketplace_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "candidate_id": data.get("candidate_id"),
                    "minting_id": data.get("minting_id"),
                    "contract_address": data.get("contract_address"),
                    "token_id": data.get("token_id"),
                    "metadata_uri": data.get("metadata_uri"),
                    "image_ipfs": data.get("image_ipfs"),
                    "marketplace": data.get("marketplace"),
                    "minting_cost": data.get("minting_cost"),
                    "next_action": "list_for_sale"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["nft_minted"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling NFT minted event: {e}")
    
    async def handle_nft_listed(self, msg):
        """Handle NFT listing completion"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="nft_listed",
                source="nft_marketplace_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "listing_id": data.get("listing_id"),
                    "minting_id": data.get("minting_id"),
                    "marketplace": data.get("marketplace"),
                    "price_eth": data.get("price_eth"),
                    "listing_duration_days": data.get("listing_duration_days"),
                    "expires_at": data.get("expires_at"),
                    "cross_listed": data.get("cross_listed", False),
                    "next_action": "monitor_sales"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["nft_listed"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling NFT listed event: {e}")
    
    async def handle_nft_sold(self, msg):
        """Handle NFT sale completion"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="nft_sold",
                source="nft_marketplace_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "sale_id": data.get("sale_id"),
                    "listing_id": data.get("listing_id"),
                    "sale_price_eth": data.get("sale_price_eth"),
                    "marketplace_fee_eth": data.get("marketplace_fee_eth"),
                    "royalty_fee_eth": data.get("royalty_fee_eth"),
                    "net_proceeds_eth": data.get("net_proceeds_eth"),
                    "buyer_address": data.get("buyer_address"),
                    "marketplace": data.get("marketplace"),
                    "next_action": "update_analytics"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["nft_sold"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling NFT sold event: {e}")
    
    async def handle_auction_ending(self, msg):
        """Handle auction ending soon alerts"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="auction_ending",
                source="nft_marketplace_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "auction_id": data.get("auction_id"),
                    "listing_id": data.get("listing_id"),
                    "marketplace": data.get("marketplace"),
                    "current_bid_eth": data.get("current_bid_eth"),
                    "reserve_price_eth": data.get("reserve_price_eth"),
                    "time_remaining_hours": data.get("time_remaining_hours"),
                    "next_action": "promote_auction"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["auction_ending"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling auction ending event: {e}")
    
    async def handle_fraud_detected(self, msg):
        """Handle fraud detection alerts"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="fraud_detected",
                source="nft_marketplace_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "fraud_type": data.get("fraud_type"),
                    "detected_items": data.get("detected_items"),
                    "blockchain_networks": data.get("blockchain_networks"),
                    "duplicate_hashes": data.get("duplicate_hashes"),
                    "severity": data.get("severity", "high"),
                    "next_action": "delist_and_investigate"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["fraud_detected"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling fraud detected event: {e}")
    
    async def handle_error_alert(self, msg):
        """Handle error alerts"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="error_alert",
                source="system_monitor",
                timestamp=datetime.now().isoformat(),
                data={
                    "error_type": data.get("error_type"),
                    "component": data.get("component"),
                    "message": data.get("message"),
                    "severity": data.get("severity", "medium"),
                    "gpu_id": data.get("gpu_id"),
                    "job_id": data.get("job_id"),
                    "suggested_action": "investigate_and_retry"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["error_alert"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling error alert: {e}")
    
    async def subscribe_to_events(self):
        """Subscribe to NATS events and bridge to n8n"""
        if not await self.connect_to_nats():
            return
            
        # GPU monitoring events
        await self.nc.subscribe("gpu.alerts.idle", cb=self.handle_gpu_idle_alert)
        await self.nc.subscribe("gpu.alerts.error", cb=self.handle_error_alert)
        
        # Job scheduling events
        await self.nc.subscribe("jobs.completed", cb=self.handle_job_completion)
        await self.nc.subscribe("jobs.failed", cb=self.handle_error_alert)
        
        # Image processing events
        await self.nc.subscribe("images.graded", cb=self.handle_image_graded)
        await self.nc.subscribe("images.processing_error", cb=self.handle_error_alert)
        
        # Batch processing events
        await self.nc.subscribe("batches.ready", cb=self.handle_batch_ready)
        await self.nc.subscribe("batches.failed", cb=self.handle_error_alert)
        
        # LoRA training events
        await self.nc.subscribe("lora.training_complete", cb=self.handle_lora_training_complete)
        await self.nc.subscribe("lora.person_grading_needed", cb=self.handle_person_grading_needed)
        await self.nc.subscribe("lora.training_failed", cb=self.handle_error_alert)
        
        # NFT marketplace events
        await self.nc.subscribe("nft.minted", cb=self.handle_nft_minted)
        await self.nc.subscribe("nft.listed", cb=self.handle_nft_listed)
        await self.nc.subscribe("nft.sold", cb=self.handle_nft_sold)
        await self.nc.subscribe("nft.auction_ending", cb=self.handle_auction_ending)
        await self.nc.subscribe("nft.fraud_detected", cb=self.handle_fraud_detected)
        
        # POD Integration Events
        await self.nc.subscribe("pod.campaign.start", cb=self.handle_pod_campaign_started)
        await self.nc.subscribe("pod.design.ready", cb=self.handle_pod_design_ready)
        await self.nc.subscribe("pod.product.published", cb=self.handle_pod_product_published)
        await self.nc.subscribe("pod.product.failed", cb=self.handle_pod_product_failed)
        await self.nc.subscribe("pod.campaign.completed", cb=self.handle_pod_campaign_completed)
        await self.nc.subscribe("pod.analytics.daily", cb=self.handle_pod_analytics_daily)
        
        logger.info("N8N Bridge subscribed to all events")
    
    # POD Integration Event Handlers
    async def handle_pod_campaign_started(self, msg):
        """Handle POD campaign start events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="pod_campaign_started",
                source="pod_integration_service",
                timestamp=datetime.now().isoformat(),
                data={
                    "campaign_id": data.get("campaign_id"),
                    "topic_id": data.get("topic_id"),
                    "trending_topic": data.get("trending_topic"),
                    "satirical_angle": data.get("satirical_angle"),
                    "virality_score": data.get("virality_score", 0),
                    "controversy_score": data.get("controversy_score", 0),
                    "source": data.get("source"),
                    "next_action": "generate_artwork"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["pod_campaign_started"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling POD campaign started: {e}")
    
    async def handle_pod_design_ready(self, msg):
        """Handle POD design ready events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="pod_design_ready",
                source="art_generation_service",
                timestamp=datetime.now().isoformat(),
                data={
                    "campaign_id": data.get("campaign_id"),
                    "design_assets": data.get("design_assets"),
                    "product_types": data.get("product_types"),
                    "satirical_copy": data.get("satirical_copy"),
                    "artwork_quality_score": data.get("quality_score", 0),
                    "next_action": "upload_to_providers"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["pod_design_ready"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling POD design ready: {e}")
    
    async def handle_pod_product_published(self, msg):
        """Handle POD product published events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="pod_product_published",
                source="pod_api_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "campaign_id": data.get("campaign_id"),
                    "provider": data.get("provider"),
                    "product_id": data.get("product_id"),
                    "product_url": data.get("product_url"),
                    "product_type": data.get("product_type"),
                    "price": data.get("price", 0),
                    "mockup_url": data.get("mockup_url"),
                    "next_action": "promote_on_social_media"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["pod_product_published"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling POD product published: {e}")
    
    async def handle_pod_product_failed(self, msg):
        """Handle POD product failed events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="pod_product_failed",
                source="pod_api_manager",
                timestamp=datetime.now().isoformat(),
                data={
                    "campaign_id": data.get("campaign_id"),
                    "provider": data.get("provider"),
                    "product_type": data.get("product_type"),
                    "error_message": data.get("error_message"),
                    "retry_count": data.get("retry_count", 0),
                    "severity": "high" if data.get("retry_count", 0) >= 3 else "medium",
                    "next_action": "retry_or_alert"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["pod_product_failed"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling POD product failed: {e}")
    
    async def handle_pod_campaign_completed(self, msg):
        """Handle POD campaign completion events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="pod_campaign_completed",
                source="pod_integration_service",
                timestamp=datetime.now().isoformat(),
                data={
                    "campaign_id": data.get("campaign_id"),
                    "total_products": data.get("total_products", 0),
                    "successful_uploads": data.get("successful_uploads", 0),
                    "failed_uploads": data.get("failed_uploads", 0),
                    "providers_used": data.get("providers_used", []),
                    "total_revenue_potential": data.get("total_revenue_potential", 0),
                    "next_action": "collect_analytics"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["pod_campaign_completed"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling POD campaign completed: {e}")
    
    async def handle_pod_analytics_daily(self, msg):
        """Handle daily POD analytics events"""
        try:
            data = json.loads(msg.data.decode())
            
            payload = N8NWebhookPayload(
                event_type="pod_analytics_daily",
                source="analytics_service",
                timestamp=datetime.now().isoformat(),
                data={
                    "date": data.get("date"),
                    "total_campaigns": data.get("total_campaigns", 0),
                    "total_products": data.get("total_products", 0),
                    "successful_uploads": data.get("successful_uploads", 0),
                    "failed_uploads": data.get("failed_uploads", 0),
                    "top_performing_providers": data.get("top_performing_providers", []),
                    "trending_topics": data.get("trending_topics", []),
                    "revenue_potential": data.get("revenue_potential", 0),
                    "next_action": "send_daily_report"
                }
            )
            
            await self.send_to_n8n(self.webhook_endpoints["pod_analytics_daily"], payload.to_dict())
            
        except Exception as e:
            logger.error(f"Error handling POD analytics daily: {e}")
    
    async def start_health_check(self):
        """Send periodic health checks to n8n"""
        while True:
            try:
                payload = N8NWebhookPayload(
                    event_type="health_check",
                    source="n8n_bridge",
                    timestamp=datetime.now().isoformat(),
                    data={
                        "status": "healthy",
                        "uptime_seconds": time.time(),
                        "connected_gpus": len([gpu for gpu in self.gpu_status.values() if gpu.status == "idle"]),
                        "active_jobs": len(self.active_jobs)
                    }
                )
                
                await self.send_to_n8n("/webhook/health-check", payload.to_dict())
                
            except Exception as e:
                logger.error(f"Health check failed: {e}")
                
            await asyncio.sleep(60)  # Every minute
    
    async def start_bridge(self):
        """Start the N8N bridge service"""
        logger.info("Starting N8N Bridge service...")
        
        # Subscribe to events
        await self.subscribe_to_events()
        
        # Start health check
        health_task = asyncio.create_task(self.start_health_check())
        
        logger.info("N8N Bridge service started successfully!")
        logger.info("Forwarding events to n8n webhooks for visual workflow automation")
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Shutting down N8N Bridge")
        finally:
            if self.nc:
                await self.nc.close()

# Example n8n workflow configurations (you would import these into n8n)
def get_example_n8n_workflows():
    """Example workflow configurations for n8n"""
    
    workflows = {
        "gpu_idle_workflow": {
            "name": "GPU Idle - Assign Work",
            "description": "When GPU becomes idle, immediately assign new work",
            "webhook": "/webhook/gpu-idle",
            "nodes": [
                {
                    "name": "Check Job Queue",
                    "type": "n8n-nodes-base.function",
                    "function": """
                    // Check if there are pending jobs
                    const jobs = $getWorkflowStaticData('jobs');
                    const pendingJobs = jobs.filter(job => job.status === 'pending');
                    
                    if (pendingJobs.length > 0) {
                        return { 
                            jobs: pendingJobs,
                            hasWork: true 
                        };
                    } else {
                        return { hasWork: false };
                    }
                    """
                },
                {
                    "name": "Assign Top Priority Job",
                    "type": "n8n-nodes-base.function",
                    "condition": "hasWork === true",
                    "function": """
                    const jobs = items[0].json.jobs;
                    const topJob = jobs.sort((a, b) => b.priority - a.priority)[0];
                    
                    return {
                        job_id: topJob.id,
                        gpu_id: $input.json.gpu_id,
                        action: "assign_job"
                    };
                    """
                },
                {
                    "name": "Send to NATS",
                    "type": "n8n-nodes-base.httpRequest",
                    "method": "POST",
                    "url": "http://localhost:8080/api/scheduler/assign-job",
                    "body": "={{ $json }}"
                }
            ]
        },
        "image_graded_workflow": {
            "name": "Image Graded - Route Content",
            "description": "Route graded images to appropriate platforms",
            "webhook": "/webhook/image-graded",
            "nodes": [
                {
                    "name": "Check Content Rating",
                    "type": "n8n-nodes-base.switch",
                    "rules": [
                        {"condition": "content_rating === 'safe'", "output": 0},
                        {"condition": "content_rating === 'suggestive'", "output": 1},
                        {"condition": "content_rating === 'adult'", "output": 2}
                    ]
                },
                {
                    "name": "Route to Clean Platforms",
                    "type": "n8n-nodes-base.httpRequest",
                    "condition": "output === 0",
                    "url": "http://localhost:8080/api/platforms/clean/publish",
                    "body": "={{ $input.json }}"
                },
                {
                    "name": "Route to Adult Platforms", 
                    "type": "n8n-nodes-base.httpRequest",
                    "condition": "output === 1 or output === 2",
                    "url": "http://localhost:8080/api/platforms/adult/publish",
                    "body": "={{ $input.json }}"
                }
            ]
        }
    }
    
    return workflows

# Usage
if __name__ == "__main__":
    import time
    
    async def main():
        bridge = N8NBridge()
        await bridge.start_bridge()
    
    asyncio.run(main())