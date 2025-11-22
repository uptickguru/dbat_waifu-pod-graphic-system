import asyncio
import aiohttp
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod
import base64
import io
from enum import Enum

class ProductType(Enum):
    TSHIRT = "tshirt"
    MUG = "mug"
    POSTER = "poster"
    STICKER = "sticker"
    PHONE_CASE = "phone_case"
    HOODIE = "hoodie"
    TOTE_BAG = "tote_bag"
    PILLOW = "pillow"

class PODService(Enum):
    PRINTIFY = "printify"
    PRINTFUL = "printful"
    GELATO = "gelato"
    PRODIGI = "prodigi"
    GOOTEN = "gooten"
    CUSTOMCAT = "customcat"
    SPOD = "spod"
    TEELAUNCH = "teelaunch"
    MERCHIZE = "merchize"
    GEARMENT = "gearment"
    JETPRINT = "jetprint"

@dataclass
class PODProduct:
    name: str
    description: str
    product_type: ProductType
    sku: str
    price: float
    currency: str
    image_data: bytes
    mockup_required: bool = True
    tags: List[str] = None
    categories: List[str] = None

@dataclass
class PODOrder:
    order_id: str
    products: List[PODProduct]
    shipping_address: Dict
    customer_info: Dict
    status: str
    created_at: datetime
    total_cost: float

@dataclass
class PODServiceConfig:
    service: PODService
    api_key: str
    api_secret: str = None
    webhook_url: str = None
    store_id: str = None
    user_id: str = None
    base_url: str = None
    rate_limit: int = 100  # requests per minute
    retry_attempts: int = 3
    timeout: int = 30

class PODServiceInterface(ABC):
    """Abstract interface for POD services"""
    
    @abstractmethod
    async def upload_product(self, product: PODProduct) -> str:
        """Upload product and return product ID"""
        pass
    
    @abstractmethod
    async def create_mockup(self, product_id: str, image_data: bytes) -> str:
        """Create product mockup and return mockup URL"""
        pass
    
    @abstractmethod
    async def publish_product(self, product_id: str, store_id: str) -> bool:
        """Publish product to store"""
        pass
    
    @abstractmethod
    async def get_product_info(self, product_id: str) -> Dict:
        """Get product information"""
        pass
    
    @abstractmethod
    async def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update product information"""
        pass
    
    @abstractmethod
    async def delete_product(self, product_id: str) -> bool:
        """Delete product"""
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> Dict:
        """Get order status"""
        pass
    
    @abstractmethod
    async def get_shipping_rates(self, product_ids: List[str], destination: Dict) -> List[Dict]:
        """Get shipping rates for products"""
        pass

class PrintifyService(PODServiceInterface):
    """Printify API integration"""
    
    def __init__(self, config: PODServiceConfig):
        self.config = config
        self.base_url = config.base_url or "https://api.printify.com/v1"
        self.logger = logging.getLogger(__name__)
        self.session = None

    async def initialize(self):
        """Initialize HTTP session"""
        self.session = aiohttp.ClientSession(
            headers={
                'Authorization': f'Bearer {self.config.api_key}',
                'Content-Type': 'application/json'
            },
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        )

    async def cleanup(self):
        """Cleanup HTTP session"""
        if self.session:
            await self.session.close()

    async def upload_product(self, product: PODProduct) -> str:
        """Upload product to Printify"""
        try:
            # First, upload image to Printify
            image_url = await self._upload_image(product.image_data)
            
            # Get blueprint ID for product type
            blueprint_id = await self._get_blueprint_id(product.product_type)
            
            # Create product
            product_data = {
                'title': product.name,
                'description': product.description,
                'blueprint_id': blueprint_id,
                'print_provider_id': 1,  # Default provider
                'variants': [
                    {
                        'id': 1,
                        'price': int(product.price * 100),  # Convert to cents
                        'is_enabled': True
                    }
                ],
                'print_areas': [
                    {
                        'variant_ids': [1],
                        'placeholders': [
                            {
                                'position': 'front',
                                'images': [
                                    {
                                        'id': image_url,
                                        'x': 0,
                                        'y': 0,
                                        'scale': 1
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
            
            async with self.session.post(f"{self.base_url}/shops/{self.config.store_id}/products.json", 
                                         json=product_data) as response:
                if response.status == 201:
                    result = await response.json()
                    return result['id']
                else:
                    raise Exception(f"Printify API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error uploading product to Printify: {e}")
            raise

    async def _upload_image(self, image_data: bytes) -> str:
        """Upload image to Printify"""
        try:
            # Convert image to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            upload_data = {
                'file_name': f'satirical_art_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png',
                'contents': image_base64
            }
            
            async with self.session.post(f"{self.base_url}/uploads/images.json", 
                                         json=upload_data) as response:
                if response.status == 201:
                    result = await response.json()
                    return result['id']
                else:
                    raise Exception(f"Printify image upload error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error uploading image to Printify: {e}")
            raise

    async def _get_blueprint_id(self, product_type: ProductType) -> int:
        """Get Printify blueprint ID for product type"""
        blueprint_mapping = {
            ProductType.TSHIRT: 1,
            ProductType.MUG: 2,
            ProductType.POSTER: 3,
            ProductType.HOODIE: 4,
            ProductType.TOTE_BAG: 5,
            ProductType.PILLOW: 6
        }
        return blueprint_mapping.get(product_type, 1)

    async def create_mockup(self, product_id: str, image_data: bytes) -> str:
        """Create product mockup"""
        try:
            # Printify automatically creates mockups when product is created
            # Return product ID as mockup reference
            return product_id
        except Exception as e:
            self.logger.error(f"Error creating Printify mockup: {e}")
            raise

    async def publish_product(self, product_id: str, store_id: str) -> bool:
        """Publish product to store"""
        try:
            publish_data = {
                'title': True,
                'description': True,
                'images': True,
                'variants': True,
                'tags': True
            }
            
            async with self.session.post(f"{self.base_url}/shops/{store_id}/products/{product_id}/publish.json", 
                                         json=publish_data) as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error publishing Printify product: {e}")
            return False

    async def get_product_info(self, product_id: str) -> Dict:
        """Get product information"""
        try:
            async with self.session.get(f"{self.base_url}/shops/{self.config.store_id}/products/{product_id}.json") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Printify API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error getting Printify product info: {e}")
            raise

    async def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update product information"""
        try:
            async with self.session.put(f"{self.base_url}/shops/{self.config.store_id}/products/{product_id}.json", 
                                      json=updates) as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error updating Printify product: {e}")
            return False

    async def delete_product(self, product_id: str) -> bool:
        """Delete product"""
        try:
            async with self.session.delete(f"{self.base_url}/shops/{self.config.store_id}/products/{product_id}.json") as response:
                return response.status == 204
                
        except Exception as e:
            self.logger.error(f"Error deleting Printify product: {e}")
            return False

    async def get_order_status(self, order_id: str) -> Dict:
        """Get order status"""
        try:
            async with self.session.get(f"{self.base_url}/shops/{self.config.store_id}/orders/{order_id}.json") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Printify API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error getting Printify order status: {e}")
            raise

    async def get_shipping_rates(self, product_ids: List[str], destination: Dict) -> List[Dict]:
        """Get shipping rates for products"""
        try:
            # This is a simplified implementation
            # Printify has complex shipping rate calculation
            return [
                {
                    'name': 'Standard Shipping',
                    'cost': 4.99,
                    'estimated_days': '5-7'
                },
                {
                    'name': 'Express Shipping',
                    'cost': 9.99,
                    'estimated_days': '2-3'
                }
            ]
        except Exception as e:
            self.logger.error(f"Error getting Printify shipping rates: {e}")
            return []

class PrintfulService(PODServiceInterface):
    """Printful API integration"""
    
    def __init__(self, config: PODServiceConfig):
        self.config = config
        self.base_url = config.base_url or "https://api.printful.com"
        self.logger = logging.getLogger(__name__)
        self.session = None

    async def initialize(self):
        """Initialize HTTP session"""
        self.session = aiohttp.ClientSession(
            headers={
                'Authorization': f'Bearer {self.config.api_key}',
                'Content-Type': 'application/json'
            },
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        )

    async def cleanup(self):
        """Cleanup HTTP session"""
        if self.session:
            await self.session.close()

    async def upload_product(self, product: PODProduct) -> str:
        """Upload product to Printful"""
        try:
            # Upload image first
            image_url = await self._upload_image(product.image_data)
            
            # Get variant ID for product type
            variant_id = await self._get_variant_id(product.product_type)
            
            # Create product
            product_data = {
                'sync_product': {
                    'name': product.name,
                    'description': product.description,
                    'thumbnail': image_url
                },
                'sync_variants': [
                    {
                        'variant_id': variant_id,
                        'retail_price': str(product.price),
                        'files': [
                            {
                                'type': 'default',
                                'url': image_url
                            }
                        ]
                    }
                ]
            }
            
            async with self.session.post(f"{self.base_url}/store/products", 
                                         json=product_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return str(result['result']['sync_product']['id'])
                else:
                    raise Exception(f"Printful API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error uploading product to Printful: {e}")
            raise

    async def _upload_image(self, image_data: bytes) -> str:
        """Upload image to Printful"""
        try:
            # Convert image to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            upload_data = {
                'file': f'data:image/png;base64,{image_base64}'
            }
            
            async with self.session.post(f"{self.base_url}/files", 
                                         json=upload_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['result']['url']
                else:
                    raise Exception(f"Printful image upload error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error uploading image to Printful: {e}")
            raise

    async def _get_variant_id(self, product_type: ProductType) -> int:
        """Get Printful variant ID for product type"""
        variant_mapping = {
            ProductType.TSHIRT: 4011,  # Unisex basic softstyle t-shirt
            ProductType.MUG: 1320,     # White ceramic mug
            ProductType.POSTER: 3,      # Enhanced matte paper poster
            ProductType.HOODIE: 4062,   # Unisex heavy blend hoodie
            ProductType.TOTE_BAG: 210,  # Cotton tote bag
            ProductType.PILLOW: 147    # Throw pillow
        }
        return variant_mapping.get(product_type, 4011)

    async def create_mockup(self, product_id: str, image_data: bytes) -> str:
        """Create product mockup"""
        try:
            # Printful creates mockups automatically
            return product_id
        except Exception as e:
            self.logger.error(f"Error creating Printful mockup: {e}")
            raise

    async def publish_product(self, product_id: str, store_id: str) -> bool:
        """Publish product to store"""
        try:
            # Printful products are automatically published when created
            return True
        except Exception as e:
            self.logger.error(f"Error publishing Printful product: {e}")
            return False

    async def get_product_info(self, product_id: str) -> Dict:
        """Get product information"""
        try:
            async with self.session.get(f"{self.base_url}/store/products/{product_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Printful API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error getting Printful product info: {e}")
            raise

    async def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update product information"""
        try:
            async with self.session.put(f"{self.base_url}/store/products/{product_id}", 
                                      json=updates) as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error updating Printful product: {e}")
            return False

    async def delete_product(self, product_id: str) -> bool:
        """Delete product"""
        try:
            async with self.session.delete(f"{self.base_url}/store/products/{product_id}") as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error deleting Printful product: {e}")
            return False

    async def get_order_status(self, order_id: str) -> Dict:
        """Get order status"""
        try:
            async with self.session.get(f"{self.base_url}/orders/{order_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Printful API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error getting Printful order status: {e}")
            raise

    async def get_shipping_rates(self, product_ids: List[str], destination: Dict) -> List[Dict]:
        """Get shipping rates for products"""
        try:
            # Simplified implementation
            return [
                {
                    'name': 'Standard',
                    'cost': 5.99,
                    'estimated_days': '3-5'
                },
                {
                    'name': 'Express',
                    'cost': 11.99,
                    'estimated_days': '1-2'
                }
            ]
        except Exception as e:
            self.logger.error(f"Error getting Printful shipping rates: {e}")
            return []

# Generic service for other POD providers
class GenericPODService(PODServiceInterface):
    """Generic POD service for providers with similar API structure"""
    
    def __init__(self, config: PODServiceConfig):
        self.config = config
        self.base_url = config.base_url
        self.logger = logging.getLogger(__name__)
        self.session = None

    async def initialize(self):
        """Initialize HTTP session"""
        headers = {
            'Authorization': f'Bearer {self.config.api_key}',
            'Content-Type': 'application/json'
        }
        
        if self.config.api_secret:
            headers['X-API-Secret'] = self.config.api_secret
            
        self.session = aiohttp.ClientSession(
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        )

    async def cleanup(self):
        """Cleanup HTTP session"""
        if self.session:
            await self.session.close()

    async def upload_product(self, product: PODProduct) -> str:
        """Upload product (generic implementation)"""
        try:
            # Upload image
            image_url = await self._upload_image(product.image_data)
            
            # Create product
            product_data = {
                'name': product.name,
                'description': product.description,
                'type': product.product_type.value,
                'price': product.price,
                'currency': product.currency,
                'image_url': image_url,
                'tags': product.tags or [],
                'categories': product.categories or []
            }
            
            async with self.session.post(f"{self.base_url}/products", 
                                         json=product_data) as response:
                if response.status in [200, 201]:
                    result = await response.json()
                    return result.get('id', result.get('product_id', ''))
                else:
                    raise Exception(f"POD API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error uploading product to {self.config.service.value}: {e}")
            raise

    async def _upload_image(self, image_data: bytes) -> str:
        """Upload image (generic implementation)"""
        try:
            # Convert image to base64
            image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            upload_data = {
                'image': image_base64,
                'filename': f'product_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
            }
            
            async with self.session.post(f"{self.base_url}/upload", 
                                         json=upload_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result.get('url', result.get('image_url', ''))
                else:
                    raise Exception(f"Image upload error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error uploading image: {e}")
            raise

    async def create_mockup(self, product_id: str, image_data: bytes) -> str:
        """Create product mockup"""
        try:
            mockup_data = {
                'product_id': product_id,
                'image_data': base64.b64encode(image_data).decode('utf-8')
            }
            
            async with self.session.post(f"{self.base_url}/mockups", 
                                         json=mockup_data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result.get('mockup_url', '')
                return product_id
                
        except Exception as e:
            self.logger.error(f"Error creating mockup: {e}")
            return product_id

    async def publish_product(self, product_id: str, store_id: str) -> bool:
        """Publish product to store"""
        try:
            publish_data = {
                'product_id': product_id,
                'store_id': store_id,
                'status': 'active'
            }
            
            async with self.session.post(f"{self.base_url}/products/{product_id}/publish", 
                                         json=publish_data) as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error publishing product: {e}")
            return False

    async def get_product_info(self, product_id: str) -> Dict:
        """Get product information"""
        try:
            async with self.session.get(f"{self.base_url}/products/{product_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error getting product info: {e}")
            raise

    async def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update product information"""
        try:
            async with self.session.put(f"{self.base_url}/products/{product_id}", 
                                      json=updates) as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error updating product: {e}")
            return False

    async def delete_product(self, product_id: str) -> bool:
        """Delete product"""
        try:
            async with self.session.delete(f"{self.base_url}/products/{product_id}") as response:
                return response.status == 200
                
        except Exception as e:
            self.logger.error(f"Error deleting product: {e}")
            return False

    async def get_order_status(self, order_id: str) -> Dict:
        """Get order status"""
        try:
            async with self.session.get(f"{self.base_url}/orders/{order_id}") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"API error: {response.status}")
                    
        except Exception as e:
            self.logger.error(f"Error getting order status: {e}")
            raise

    async def get_shipping_rates(self, product_ids: List[str], destination: Dict) -> List[Dict]:
        """Get shipping rates for products"""
        try:
            # Generic shipping rates
            return [
                {
                    'name': 'Standard Shipping',
                    'cost': 4.50,
                    'estimated_days': '5-8'
                },
                {
                    'name': 'Expedited Shipping',
                    'cost': 8.50,
                    'estimated_days': '2-4'
                }
            ]
        except Exception as e:
            self.logger.error(f"Error getting shipping rates: {e}")
            return []

class PODServiceFactory:
    """Factory for creating POD service instances"""
    
    @staticmethod
    def create_service(service: PODService, config: PODServiceConfig) -> PODServiceInterface:
        """Create POD service instance"""
        if service == PODService.PRINTIFY:
            return PrintifyService(config)
        elif service == PODService.PRINTFUL:
            return PrintfulService(config)
        else:
            # Generic service for other providers
            return GenericPODService(config)

class PODAPIManager:
    """Main POD API manager that coordinates multiple services"""
    
    def __init__(self):
        self.services: Dict[PODService, PODServiceInterface] = {}
        self.configs: Dict[PODService, PODServiceConfig] = {}
        self.logger = logging.getLogger(__name__)
        
        # Service configurations with base URLs
        self.service_configs = {
            PODService.PRINTIFY: {
                'base_url': 'https://api.printify.com/v1',
                'rate_limit': 100
            },
            PODService.PRINTFUL: {
                'base_url': 'https://api.printful.com',
                'rate_limit': 120
            },
            PODService.GELATO: {
                'base_url': 'https://api.gelato.com/v1',
                'rate_limit': 80
            },
            PODService.PRODIGI: {
                'base_url': 'https://api.prodigi.com/v4.0',
                'rate_limit': 60
            },
            PODService.GOOTEN: {
                'base_url': 'https://api.gooten.com/api',
                'rate_limit': 90
            },
            PODService.CUSTOMCAT: {
                'base_url': 'https://api.customcat.com/api',
                'rate_limit': 70
            },
            PODService.SPOD: {
                'base_url': 'https://api.spod.com/api/v2',
                'rate_limit': 85
            },
            PODService.TEELAUNCH: {
                'base_url': 'https://api.teelaunch.com/api',
                'rate_limit': 75
            },
            PODService.MERCHIZE: {
                'base_url': 'https://api.merchize.com/api',
                'rate_limit': 65
            },
            PODService.GEARMENT: {
                'base_url': 'https://api.gearment.com/api',
                'rate_limit': 55
            },
            PODService.JETPRINT: {
                'base_url': 'https://api.jetprint.app/api',
                'rate_limit': 50
            }
        }

    async def initialize_service(self, service: PODService, api_key: str, **kwargs) -> bool:
        """Initialize a POD service"""
        try:
            config_data = self.service_configs.get(service, {})
            
            config = PODServiceConfig(
                service=service,
                api_key=api_key,
                base_url=config_data.get('base_url'),
                rate_limit=config_data.get('rate_limit', 100),
                **kwargs
            )
            
            service_instance = PODServiceFactory.create_service(service, config)
            await service_instance.initialize()
            
            self.services[service] = service_instance
            self.configs[service] = config
            
            self.logger.info(f"Initialized POD service: {service.value}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error initializing POD service {service.value}: {e}")
            return False

    async def upload_product_to_all(self, product: PODProduct) -> Dict[PODService, str]:
        """Upload product to all configured services"""
        results = {}
        
        # Create tasks for parallel upload
        tasks = []
        for service, service_instance in self.services.items():
            task = asyncio.create_task(self._upload_to_service(service_instance, product))
            tasks.append((service, task))
        
        # Wait for all uploads to complete
        for service, task in tasks:
            try:
                product_id = await task
                results[service] = product_id
                self.logger.info(f"Successfully uploaded to {service.value}: {product_id}")
            except Exception as e:
                self.logger.error(f"Failed to upload to {service.value}: {e}")
                results[service] = None
        
        return results

    async def _upload_to_service(self, service: PODServiceInterface, product: PODProduct) -> str:
        """Upload product to a specific service"""
        return await service.upload_product(product)

    async def create_mockups_for_all(self, product_ids: Dict[PODService, str], image_data: bytes) -> Dict[PODService, str]:
        """Create mockups for all services"""
        results = {}
        
        tasks = []
        for service, product_id in product_ids.items():
            if product_id and service in self.services:
                service_instance = self.services[service]
                task = asyncio.create_task(service_instance.create_mockup(product_id, image_data))
                tasks.append((service, task))
        
        for service, task in tasks:
            try:
                mockup_url = await task
                results[service] = mockup_url
            except Exception as e:
                self.logger.error(f"Failed to create mockup for {service.value}: {e}")
                results[service] = None
        
        return results

    async def publish_products(self, product_ids: Dict[PODService, str], store_ids: Dict[PODService, str]) -> Dict[PODService, bool]:
        """Publish products to stores"""
        results = {}
        
        tasks = []
        for service, product_id in product_ids.items():
            if product_id and service in self.services and service in store_ids:
                service_instance = self.services[service]
                store_id = store_ids[service]
                task = asyncio.create_task(service_instance.publish_product(product_id, store_id))
                tasks.append((service, task))
        
        for service, task in tasks:
            try:
                success = await task
                results[service] = success
            except Exception as e:
                self.logger.error(f"Failed to publish for {service.value}: {e}")
                results[service] = False
        
        return results

    async def get_service_status(self, service: PODService) -> Dict:
        """Get status of a specific service"""
        if service not in self.services:
            return {'status': 'not_configured'}
        
        try:
            # Try a simple API call to check service status
            service_instance = self.services[service]
            # This would be a service-specific health check
            return {'status': 'active', 'last_check': datetime.now().isoformat()}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    async def get_all_services_status(self) -> Dict[PODService, Dict]:
        """Get status of all services"""
        results = {}
        
        for service in PODService:
            results[service] = await self.get_service_status(service)
        
        return results

    async def cleanup(self):
        """Cleanup all services"""
        for service_instance in self.services.values():
            try:
                await service_instance.cleanup()
            except Exception as e:
                self.logger.error(f"Error cleaning up service: {e}")

# Usage example
async def main():
    # Initialize POD API manager
    manager = PODAPIManager()
    
    # Configure services (would use real API keys in production)
    services_to_init = [
        (PODService.PRINTIFY, "your_printify_api_key"),
        (PODService.PRINTFUL, "your_printful_api_key"),
        (PODService.GELATO, "your_gelato_api_key"),
        (PODService.PRODIGI, "your_prodigi_api_key")
    ]
    
    # Initialize services
    for service, api_key in services_to_init:
        success = await manager.initialize_service(service, api_key)
        print(f"Initialized {service.value}: {success}")
    
    # Create a sample product
    sample_image_data = b'fake_image_data'  # Would be real image data
    product = PODProduct(
        name="Satirical AI Art - Coffee Crisis",
        description="Funny take on AI trying to make coffee with USB cables",
        product_type=ProductType.TSHIRT,
        sku="SAT-AI-COFFEE-001",
        price=24.99,
        currency="USD",
        image_data=sample_image_data,
        tags=["satirical", "ai", "coffee", "funny"],
        categories=["humor", "technology"]
    )
    
    try:
        # Upload to all services
        print("Uploading product to all services...")
        upload_results = await manager.upload_product_to_all(product)
        
        print("Upload results:")
        for service, product_id in upload_results.items():
            print(f"  {service.value}: {product_id}")
        
        # Create mockups
        print("\nCreating mockups...")
        mockup_results = await manager.create_mockups_for_all(upload_results, sample_image_data)
        
        print("Mockup results:")
        for service, mockup_url in mockup_results.items():
            print(f"  {service.value}: {mockup_url}")
        
        # Get service status
        print("\nService status:")
        status = await manager.get_all_services_status()
        for service, service_status in status.items():
            print(f"  {service.value}: {service_status['status']}")
    
    finally:
        await manager.cleanup()

if __name__ == "__main__":
    asyncio.run(main())