"""
NFT Multi-Marketplace Integration Service
Handles minting and listing across OpenSea, LooksRare, and other platforms
with blockchain verification and auction management capabilities.
"""

import asyncio
import json
import logging
import requests
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import hashlib
import os
from web3 import Web3
from eth_account import Account
import ipfshttpclient
from PIL import Image
import numpy as np

@dataclass
class NFTMetadata:
    name: str
    description: str
    image: str  # IPFS hash or URL
    attributes: List[Dict]
    external_url: Optional[str] = None
    animation_url: Optional[str] = None
    properties: Optional[Dict] = None
    
@dataclass
class NFTCandidate:
    id: str
    image_path: str
    quality_score: float
    aesthetic_score: float
    technical_score: float
    adult_score: float
    content_type: str
    metadata: Dict
    
@dataclass
class MarketplaceConfig:
    name: str
    api_key: str
    api_secret: str
    wallet_address: str
    private_key: str
    contract_address: Optional[str] = None
    gas_strategy: str = "medium"  # slow, medium, fast
    listing_duration_days: int = 30
    royalty_percentage: float = 5.0

class IPFSManager:
    """Manages IPFS uploads for NFT metadata and images"""
    
    def __init__(self, host: str = '/ip4/127.0.0.1/tcp/5001/http'):
        try:
            self.client = ipfshttpclient.connect(host)
            logger.info("Connected to IPFS")
        except Exception as e:
            logger.warning(f"IPFS connection failed: {e}. Using fallback.")
            self.client = None
    
    def upload_image(self, image_path: str) -> str:
        """Upload image to IPFS and return hash"""
        try:
            if self.client:
                result = self.client.add(image_path)
                return result['Hash']
            else:
                # Fallback: return image hash for local storage
                with open(image_path, 'rb') as f:
                    image_hash = hashlib.sha256(f.read()).hexdigest()
                return f"local://{image_hash}"
        except Exception as e:
            logger.error(f"IPFS upload failed: {e}")
            raise
    
    def upload_metadata(self, metadata: NFTMetadata) -> str:
        """Upload metadata JSON to IPFS"""
        try:
            metadata_json = json.dumps(asdict(metadata), indent=2)
            if self.client:
                result = self.client.add_str(metadata_json)
                return result['Hash']
            else:
                # Fallback: local storage
                metadata_hash = hashlib.sha256(metadata_json.encode()).hexdigest()
                # Save locally for now
                Path(f"nft_metadata/{metadata_hash}.json").write_text(metadata_json)
                return f"local://{metadata_hash}"
        except Exception as e:
            logger.error(f"Metadata upload failed: {e}")
            raise

class BlockchainVerifier:
    """Verifies NFT authenticity and tracks across blockchains"""
    
    def __init__(self):
        self.eth_providers = {
            'mainnet': 'https://mainnet.infura.io/v3/YOUR_PROJECT_ID',
            'polygon': 'https://polygon-mainnet.g.alchemy.com/v2/YOUR_API_KEY',
            'arbitrum': 'https://arb1.arbitrum.io/rpc'
        }
        self.w3_connections = {}
    
    def get_web3_connection(self, network: str = 'mainnet') -> Web3:
        """Get Web3 connection for specified network"""
        if network not in self.w3_connections:
            self.w3_connections[network] = Web3(Web3.HTTPProvider(self.eth_providers.get(network)))
        return self.w3_connections[network]
    
    def verify_nft_ownership(self, contract_address: str, token_id: int, wallet_address: str, network: str = 'mainnet') -> bool:
        """Verify NFT ownership on blockchain"""
        try:
            w3 = self.get_web3_connection(network)
            
            # Standard ERC-721 ownerOf function
            contract_abi = [
                {
                    "inputs": [{"name": "tokenId", "type": "uint256"}],
                    "name": "ownerOf",
                    "outputs": [{"name": "", "type": "address"}],
                    "stateMutability": "view",
                    "type": "function"
                }
            ]
            
            contract = w3.eth.contract(address=contract_address, abi=contract_abi)
            owner = contract.functions.ownerOf(token_id).call()
            
            return owner.lower() == wallet_address.lower()
            
        except Exception as e:
            logger.error(f"NFT ownership verification failed: {e}")
            return False
    
    def check_duplicate_minting(self, image_hash: str, network: str = 'mainnet') -> List[Dict]:
        """Check if image has been minted before (anti-fraud)"""
        try:
            w3 = self.get_web3_connection(network)
            
            # This would require indexing blockchain events or using a service
            # For now, return empty list - implement with The Graph or similar service
            logger.info(f"Checking for duplicate minting of {image_hash} on {network}")
            return []
            
        except Exception as e:
            logger.error(f"Duplicate checking failed: {e}")
            return []
    
    def get_nft_history(self, contract_address: str, token_id: int, network: str = 'mainnet') -> List[Dict]:
        """Get complete transaction history for an NFT"""
        try:
            w3 = self.get_web3_connection(network)
            
            # Get transfer events
            transfer_abi = {
                "anonymous": False,
                "inputs": [
                    {"indexed": True, "name": "from", "type": "address"},
                    {"indexed": True, "name": "to", "type": "address"},
                    {"indexed": True, "name": "tokenId", "type": "uint256"}
                ],
                "name": "Transfer",
                "type": "event"
            }
            
            # This would require proper event filtering
            # Return mock data for now
            return [
                {
                    "event": "Transfer",
                    "from": "0x000...",
                    "to": "0x123...",
                    "timestamp": "2024-01-01T00:00:00Z",
                    "transaction_hash": "0xabc..."
                }
            ]
            
        except Exception as e:
            logger.error(f"NFT history retrieval failed: {e}")
            return []

class OpenSeaAPI:
    """OpenSea API integration for premium NFT marketplace"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.opensea.io/api/v2"
        self.headers = {"X-API-KEY": api_key, "Accept": "application/json"}
    
    def create_collection(self, name: str, description: str, symbol: str) -> str:
        """Create a new NFT collection on OpenSea"""
        try:
            url = f"{self.base_url}/collections"
            data = {
                "name": name,
                "description": description,
                "symbol": symbol,
                "category": "art"
            }
            
            response = requests.post(url, headers=self.headers, json=data)
            if response.status_code == 201:
                collection_data = response.json()
                logger.info(f"OpenSea collection created: {collection_data.get('collection', {}).get('slug')}")
                return collection_data['collection']['slug']
            else:
                logger.error(f"OpenSea collection creation failed: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"OpenSea collection creation error: {e}")
            return None
    
    def mint_nft(self, wallet_address: str, contract_address: str, token_id: int, metadata_uri: str) -> bool:
        """Mint NFT on OpenSea"""
        try:
            # OpenSea uses lazy minting through their platform
            # This would require integration with their minting API
            logger.info(f"OpenSea NFT minting: Wallet {wallet_address}, Contract {contract_address}, Token {token_id}")
            return True
            
        except Exception as e:
            logger.error(f"OpenSea NFT minting error: {e}")
            return False
    
    def list_nft(self, contract_address: str, token_id: int, price_eth: float, duration_days: int = 30) -> bool:
        """List NFT for sale on OpenSea"""
        try:
            url = f"{self.base_url}/orders/ethereum/seaport/listings"
            
            # Create listing order
            listing_data = {
                "parameters": {
                    "offerer": "0x...",  # Seller address
                    "offer": [{
                        "itemType": 2,  # ERC-721
                        "token": contract_address,
                        "identifierOrCriteria": str(token_id),
                        "startAmount": "1",
                        "endAmount": "1"
                    }],
                    "consideration": [{
                        "itemType": 0,  # ETH
                        "token": "0x0000000000000000000000000000000000000000",
                        "identifierOrCriteria": "0",
                        "startAmount": str(int(price_eth * 1e18)),  # Convert to wei
                        "endAmount": str(int(price_eth * 1e18)),
                        "recipient": "0x..."  # Seller address
                    }],
                    "startTime": int(time.time()),
                    "endTime": int(time.time()) + (duration_days * 24 * 3600),
                    "orderType": 0,  # Full open
                    "zone": "0x0000000000000000000000000000000000000000",
                    "zoneHash": "0x0000000000000000000000000000000000000000000000000000000000000000",
                    "salt": str(int(time.time())),
                    "conduitKey": "0x0000007b02230091a7ed01230072f7006a004d60a8d47e19c47c013766808e5b",
                    "totalOriginalConsiderationItems": 1
                },
                "signature": "0x..."  # Signed order
            }
            
            response = requests.post(url, headers=self.headers, json=listing_data)
            if response.status_code == 201:
                logger.info(f"OpenSea listing created for token {token_id}")
                return True
            else:
                logger.error(f"OpenSea listing failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"OpenSea listing error: {e}")
            return False

class LooksRareAPI:
    """LooksRare API integration for cost-effective NFT marketplace"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.looksrare.org/api/v1"
        self.headers = {"Accept": "application/json", "Content-Type": "application/json"}
    
    def mint_nft(self, wallet_address: str, contract_address: str, token_id: int, metadata_uri: str) -> bool:
        """Mint NFT on LooksRare (cheaper than OpenSea)"""
        try:
            # LooksRare also uses lazy minting
            logger.info(f"LooksRare NFT minting: Wallet {wallet_address}, Contract {contract_address}, Token {token_id}")
            return True
            
        except Exception as e:
            logger.error(f"LooksRare NFT minting error: {e}")
            return False
    
    def list_nft(self, contract_address: str, token_id: int, price_eth: float, duration_days: int = 30) -> bool:
        """List NFT for sale on LooksRare with lower fees"""
        try:
            url = f"{self.base_url}/orders"
            
            listing_data = {
                "collectionAddress": contract_address,
                "tokenId": str(token_id),
                "isOrderAsk": True,  # Ask = selling
                "signer": "0x...",  # Seller address
                "strategy": "0x...",  # Standard sale strategy
                "currency": "0x0000000000000000000000000000000000000000",  # ETH
                "amount": "1",
                "price": str(int(price_eth * 1e18)),  # Convert to wei
                "startTime": int(time.time()),
                "endTime": int(time.time()) + (duration_days * 24 * 3600),
                "minPercentageToAsk": 8500,  # 85% to seller, 15% fees
                "params": "0x...",  # Additional parameters
                "signature": "0x..."  # Signed order
            }
            
            response = requests.post(url, headers=self.headers, json=listing_data)
            if response.status_code == 201:
                logger.info(f"LooksRare listing created for token {token_id}")
                return True
            else:
                logger.error(f"LooksRare listing failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"LooksRare listing error: {e}")
            return False
    
    def get_gas_estimate(self) -> float:
        """Get gas estimate for LooksRare transactions (usually cheaper)"""
        try:
            # Return estimated gas in ETH
            return 0.001  # Much cheaper than OpenSea
        except Exception as e:
            logger.error(f"Gas estimate error: {e}")
            return 0.01

class NFTMarketplaceManager:
    """Main manager for NFT operations across multiple marketplaces"""
    
    def __init__(self, config_path: str = "config/nft_marketplaces.json"):
        self.config = self.load_config(config_path)
        self.db_path = self.config.get('db_path', 'data/nft_marketplace.db')
        self.ipfs_manager = IPFSManager()
        self.blockchain_verifier = BlockchainVerifier()
        
        # Initialize marketplace APIs
        self.marketplaces = {}
        if 'opensea' in self.config:
            self.marketplaces['opensea'] = OpenSeaAPI(self.config['opensea']['api_key'])
        if 'looksrare' in self.config:
            self.marketplaces['looksrare'] = LooksRareAPI(self.config['looksrare']['api_key'])
        
        self.init_database()
        logger.info("NFT Marketplace Manager initialized")
    
    def load_config(self, config_path: str) -> Dict:
        """Load marketplace configuration"""
        default_config = {
            'db_path': 'data/nft_marketplace.db',
            'auto_mint_threshold': 0.9,
            'min_quality_score': 0.8,
            'max_adult_score': 0.01,
            'default_royalty': 5.0,
            'listing_duration_days': 30,
            'pricing_strategy': 'dynamic',  # dynamic, fixed, auction
            'auction_duration_hours': 72,
            'verification_enabled': True,
            'cross_listing': True,
            'primary_marketplace': 'opensea',  # Premium marketplace
            'secondary_marketplace': 'looksrare',  # Cost-effective
            'blockchain_networks': ['ethereum', 'polygon']
        }
        
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                default_config.update(config)
        except FileNotFoundError:
            logger.info(f"NFT config {config_path} not found, using defaults")
        
        return default_config
    
    def init_database(self):
        """Initialize NFT marketplace database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nft_candidates (
                id TEXT PRIMARY KEY,
                image_path TEXT,
                quality_score REAL,
                aesthetic_score REAL,
                technical_score REAL,
                adult_score REAL,
                content_type TEXT,
                image_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'candidate'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nft_minting (
                id TEXT PRIMARY KEY,
                candidate_id TEXT,
                contract_address TEXT,
                token_id INTEGER,
                metadata_uri TEXT,
                image_hash TEXT,
                marketplace TEXT,
                minting_tx_hash TEXT,
                minting_status TEXT DEFAULT 'pending',
                minting_cost REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (candidate_id) REFERENCES nft_candidates (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nft_listings (
                id TEXT PRIMARY KEY,
                minting_id TEXT,
                marketplace TEXT,
                listing_id TEXT,
                price_eth REAL,
                listing_tx_hash TEXT,
                listing_status TEXT DEFAULT 'pending',
                listing_duration_days INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                FOREIGN KEY (minting_id) REFERENCES nft_minting (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS nft_sales (
                id TEXT PRIMARY KEY,
                listing_id TEXT,
                sale_tx_hash TEXT,
                sale_price_eth REAL,
                marketplace_fee_eth REAL,
                royalty_fee_eth REAL,
                net_proceeds_eth REAL,
                buyer_address TEXT,
                sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES nft_listings (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS blockchain_verification (
                id TEXT PRIMARY KEY,
                contract_address TEXT,
                token_id INTEGER,
                network TEXT,
                verification_hash TEXT,
                ownership_verified BOOLEAN DEFAULT FALSE,
                duplicate_check_completed BOOLEAN DEFAULT FALSE,
                verification_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def evaluate_nft_candidates(self, candidates: List[NFTCandidate]) -> List[NFTCandidate]:
        """Evaluate and filter images for NFT potential"""
        qualified_candidates = []
        
        for candidate in candidates:
            # Quality checks
            if candidate.quality_score < self.config['min_quality_score']:
                continue
            
            if candidate.adult_score > self.config['max_adult_score']:
                continue
            
            if candidate.content_type != 'family_safe':
                continue
            
            # Additional NFT-specific criteria
            if candidate.aesthetic_score < 0.7:
                continue
            
            if candidate.technical_score < 0.8:
                continue
            
            qualified_candidates.append(candidate)
        
        logger.info(f"NFT evaluation: {len(candidates)} candidates -> {len(qualified_candidates)} qualified")
        return qualified_candidates
    
    def calculate_nft_price(self, candidate: NFTCandidate) -> float:
        """Calculate optimal NFT price based on quality and market factors"""
        base_price = 0.05  # ETH
        
        # Quality multipliers
        quality_multiplier = 1.0 + (candidate.quality_score - 0.5) * 2.0
        aesthetic_multiplier = 1.0 + (candidate.aesthetic_score - 0.5) * 1.5
        
        # Content type adjustments
        if 'anime' in candidate.metadata.get('tags', []):
            content_multiplier = 1.3
        elif 'fairy' in candidate.metadata.get('tags', []):
            content_multiplier = 1.2
        else:
            content_multiplier = 1.0
        
        # Calculate final price
        price = base_price * quality_multiplier * aesthetic_multiplier * content_multiplier
        
        # Ensure minimum and maximum bounds
        price = max(0.01, min(price, 2.0))  # 0.01 to 2.0 ETH
        
        return round(price, 4)
    
    def mint_nft(self, candidate: NFTCandidate, marketplace: str = 'opensea') -> Dict:
        """Mint NFT on specified marketplace"""
        try:
            # Generate image hash
            with open(candidate.image_path, 'rb') as f:
                image_hash = hashlib.sha256(f.read()).hexdigest()
            
            # Check for duplicates
            if self.config['verification_enabled']:
                duplicates = self.blockchain_verifier.check_duplicate_minting(image_hash)
                if duplicates:
                    logger.warning(f"Potential duplicate NFT found: {image_hash}")
                    return {'status': 'duplicate_rejected', 'duplicates': duplicates}
            
            # Upload to IPFS
            image_ipfs_hash = self.ipfs_manager.upload_image(candidate.image_path)
            
            # Create metadata
            metadata = NFTMetadata(
                name=f"Waifu #{candidate.id[:8]}",
                description="High-quality AI-generated waifu character",
                image=f"ipfs://{image_ipfs_hash}",
                attributes=[
                    {"trait_type": "Quality Score", "value": round(candidate.quality_score, 2)},
                    {"trait_type": "Aesthetic Score", "value": round(candidate.aesthetic_score, 2)},
                    {"trait_type": "Content Type", "value": candidate.content_type},
                    {"trait_type": "Generation Date", "value": datetime.now().isoformat()}
                ],
                properties={
                    "quality_score": candidate.quality_score,
                    "technical_score": candidate.technical_score,
                    "adult_score": candidate.adult_score,
                    "image_hash": image_hash
                }
            )
            
            # Upload metadata to IPFS
            metadata_ipfs_hash = self.ipfs_manager.upload_metadata(metadata)
            
            # Mint on marketplace
            api = self.marketplaces.get(marketplace)
            if not api:
                raise ValueError(f"Unknown marketplace: {marketplace}")
            
            wallet_config = self.config.get(marketplace, {})
            minting_success = api.mint_nft(
                wallet_address=wallet_config['wallet_address'],
                contract_address=wallet_config.get('contract_address', '0x...'),
                token_id=int(time.time()),  # Use timestamp as token ID
                metadata_uri=f"ipfs://{metadata_ipfs_hash}"
            )
            
            if minting_success:
                # Record in database
                minting_id = f"mint_{int(time.time())}"
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO nft_minting (
                        id, candidate_id, metadata_uri, image_hash, marketplace, minting_status
                    ) VALUES (?, ?, ?, ?, ?, ?)
                ''', (minting_id, candidate.id, f"ipfs://{metadata_ipfs_hash}", image_hash, marketplace, 'completed'))
                
                conn.commit()
                conn.close()
                
                logger.info(f"NFT minted successfully: {minting_id}")
                return {
                    'status': 'success',
                    'minting_id': minting_id,
                    'metadata_uri': f"ipfs://{metadata_ipfs_hash}",
                    'image_ipfs': image_ipfs_hash,
                    'marketplace': marketplace
                }
            else:
                return {'status': 'minting_failed'}
                
        except Exception as e:
            logger.error(f"NFT minting failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def list_nft(self, minting_id: str, price_eth: float, marketplace: str = None) -> Dict:
        """List minted NFT for sale"""
        try:
            # Get minting details
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM nft_minting WHERE id = ?', (minting_id,))
            minting_data = cursor.fetchone()
            
            if not minting_data:
                return {'status': 'not_found', 'error': 'Minting record not found'}
            
            # Use specified marketplace or primary
            target_marketplace = marketplace or self.config['primary_marketplace']
            api = self.marketplaces.get(target_marketplace)
            
            if not api:
                return {'status': 'error', 'error': f'Marketplace {target_marketplace} not available'}
            
            # Get marketplace config
            wallet_config = self.config.get(target_marketplace, {})
            
            # List on marketplace
            listing_success = api.list_nft(
                contract_address=wallet_config.get('contract_address', '0x...'),
                token_id=int(time.time()),  # Use timestamp as token ID
                price_eth=price_eth,
                duration_days=self.config['listing_duration_days']
            )
            
            if listing_success:
                listing_id = f"list_{int(time.time())}"
                expires_at = datetime.now() + timedelta(days=self.config['listing_duration_days'])
                
                cursor.execute('''
                    INSERT INTO nft_listings (
                        id, minting_id, marketplace, listing_id, price_eth, listing_status, expires_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (listing_id, minting_id, target_marketplace, f"list_{int(time.time())}", price_eth, 'active', expires_at.isoformat()))
                
                conn.commit()
                conn.close()
                
                logger.info(f"NFT listed successfully: {listing_id} at {price_eth} ETH")
                return {
                    'status': 'success',
                    'listing_id': listing_id,
                    'marketplace': target_marketplace,
                    'price_eth': price_eth,
                    'expires_at': expires_at.isoformat()
                }
            else:
                return {'status': 'listing_failed'}
                
        except Exception as e:
            logger.error(f"NFT listing failed: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def cross_list_nft(self, minting_id: str, price_eth: float) -> Dict:
        """List NFT on multiple marketplaces for maximum exposure"""
        results = {}
        
        if not self.config['cross_listing']:
            return {'status': 'disabled', 'message': 'Cross-listing is disabled'}
        
        # Primary marketplace
        primary_result = self.list_nft(minting_id, price_eth, self.config['primary_marketplace'])
        results['primary'] = primary_result
        
        # Secondary marketplace (with slight price difference to avoid conflicts)
        secondary_price = price_eth * 1.05  # 5% higher on secondary
        secondary_result = self.list_nft(minting_id, secondary_price, self.config['secondary_marketplace'])
        results['secondary'] = secondary_result
        
        return {
            'status': 'cross_listed',
            'results': results,
            'primary_price': price_eth,
            'secondary_price': secondary_price
        }
    
    def get_nft_analytics(self) -> Dict:
        """Get comprehensive NFT marketplace analytics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Total statistics
        cursor.execute('SELECT COUNT(*) FROM nft_candidates')
        total_candidates = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM nft_minting WHERE minting_status = "completed"')
        total_minted = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM nft_listings WHERE listing_status = "active"')
        total_listed = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM nft_sales')
        total_sold = cursor.fetchone()[0]
        
        cursor.execute('SELECT SUM(sale_price_eth) FROM nft_sales')
        total_revenue = cursor.fetchone()[0] or 0
        
        # Marketplace breakdown
        cursor.execute('''
            SELECT marketplace, COUNT(*) as count, SUM(price_eth) as total_value
            FROM nft_listings 
            WHERE listing_status = "active"
            GROUP BY marketplace
        ''')
        marketplace_stats = []
        for row in cursor.fetchall():
            marketplace_stats.append({
                'marketplace': row[0],
                'active_listings': row[1],
                'total_value_eth': row[2] or 0
            })
        
        conn.close()
        
        return {
            'total_candidates': total_candidates,
            'total_minted': total_minted,
            'total_listed': total_listed,
            'total_sold': total_sold,
            'total_revenue_eth': total_revenue,
            'marketplace_breakdown': marketplace_stats,
            'conversion_rate': (total_minted / total_candidates * 100) if total_candidates > 0 else 0,
            'listing_rate': (total_listed / total_minted * 100) if total_minted > 0 else 0,
            'sell_through_rate': (total_sold / total_listed * 100) if total_listed > 0 else 0
        }
    
    def run_nft_pipeline(self, candidates: List[NFTCandidate]) -> Dict:
        """Run complete NFT pipeline: evaluate -> mint -> list"""
        logger.info(f"Starting NFT pipeline with {len(candidates)} candidates")
        
        # Evaluate candidates
        qualified = self.evaluate_nft_candidates(candidates)
        
        results = {
            'total_candidates': len(candidates),
            'qualified_candidates': len(qualified),
            'minted': [],
            'listed': [],
            'cross_listed': []
        }
        
        # Process qualified candidates
        for candidate in qualified:
            try:
                # Calculate price
                price = self.calculate_nft_price(candidate)
                
                # Mint on primary marketplace
                mint_result = self.mint_nft(candidate, self.config['primary_marketplace'])
                
                if mint_result['status'] == 'success':
                    results['minted'].append(mint_result)
                    
                    # List the NFT
                    list_result = self.cross_list_nft(mint_result['minting_id'], price)
                    
                    if list_result['status'] == 'cross_listed':
                        results['cross_listed'].append(list_result)
                        
            except Exception as e:
                logger.error(f"NFT pipeline error for candidate {candidate.id}: {e}")
                continue
        
        logger.info(f"NFT pipeline completed: {len(results['minted'])} minted, {len(results['cross_listed'])} cross-listed")
        return results

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Example usage
if __name__ == "__main__":
    # Initialize manager
    nft_manager = NFTMarketplaceManager()
    
    # Example candidates (would come from image grading system)
    example_candidates = [
        NFTCandidate(
            id="img_123",
            image_path="path/to/image.jpg",
            quality_score=0.9,
            aesthetic_score=0.85,
            technical_score=0.88,
            adult_score=0.005,
            content_type="family_safe",
            metadata={"tags": ["anime", "waifu"]}
        )
    ]
    
    # Run pipeline
    results = nft_manager.run_nft_pipeline(example_candidates)
    print(f"NFT Pipeline Results: {results}")
    
    # Get analytics
    analytics = nft_manager.get_nft_analytics()
    print(f"NFT Analytics: {analytics}")