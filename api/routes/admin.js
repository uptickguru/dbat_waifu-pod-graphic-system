import express from 'express'
const router = express.Router()

// Mock data - in production, this would come from your database
let apiKeys = [
  {
    id: '1',
    service: 'OpenAI',
    key_name: 'Production Key',
    key_value: 'sk-proj-1234567890abcdef',
    is_encrypted: false,
    is_active: true,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  },
  {
    id: '2',
    service: 'OnlyFans',
    key_name: 'Main Account',
    key_value: 'of_api_key_12345',
    is_encrypted: true,
    is_active: true,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  }
]

let wallets = [
  {
    id: '1',
    blockchain: 'Ethereum',
    wallet_address: '0x742d35Cc6634C0532925a3b8D4e6D3b6e8d3e4f5',
    private_key: 'encrypted_private_key_123',
    wallet_type: 'metamask',
    is_active: true,
    balance: '1.234 ETH',
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  }
]

let channels = [
  {
    id: '1',
    name: 'Family Safe Waifus',
    description: 'Clean anime-style characters for family-friendly platforms',
    channel_type: 'family',
    is_active: true,
    max_adult_score: 0.03,
    platforms: ['Instagram', 'Facebook', 'Etsy'],
    tags: ['waifu', 'anime', 'clean', 'family'],
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  },
  {
    id: '2',
    name: 'Premium Adult Content',
    description: 'Adult-oriented content for OnlyFans and similar platforms',
    channel_type: 'adult',
    is_active: true,
    max_adult_score: 1.0,
    platforms: ['OnlyFans', 'Fansly', 'LoyalFans'],
    tags: ['waifu', 'adult', 'premium'],
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  }
]

let systemConfigs = [
  {
    id: '1',
    config_key: 'adult_content_threshold',
    config_value: 0.03,
    config_type: 'number',
    description: 'Maximum adult content score allowed (0.00 - 1.00)',
    is_encrypted: false,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  },
  {
    id: '2',
    config_key: 'batch_size',
    config_value: 30,
    config_type: 'number',
    description: 'Number of images to generate per batch',
    is_encrypted: false,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  },
  {
    id: '3',
    config_key: 'quality_threshold',
    config_value: 0.7,
    config_type: 'number',
    description: 'Minimum quality score for image acceptance',
    is_encrypted: false,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z'
  }
]

// API Keys Routes
router.get('/api-keys', (req, res) => {
  res.json(apiKeys)
})

router.post('/api-keys', (req, res) => {
  const { service, key_name, key_value } = req.body
  
  const newKey = {
    id: Date.now().toString(),
    service,
    key_name,
    key_value,
    is_encrypted: false,
    is_active: true,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }
  
  apiKeys.push(newKey)
  res.json(newKey)
})

router.put('/api-keys/:id/toggle', (req, res) => {
  const { id } = req.params
  const { is_active } = req.body
  
  const key = apiKeys.find(k => k.id === id)
  if (!key) {
    return res.status(404).json({ error: 'API key not found' })
  }
  
  key.is_active = is_active
  key.updated_at = new Date().toISOString()
  
  res.json(key)
})

router.delete('/api-keys/:id', (req, res) => {
  const { id } = req.params
  apiKeys = apiKeys.filter(k => k.id !== id)
  res.json({ success: true })
})

// Wallets Routes
router.get('/wallets', (req, res) => {
  res.json(wallets)
})

router.post('/wallets', (req, res) => {
  const { blockchain, wallet_address, private_key, wallet_type } = req.body
  
  const newWallet = {
    id: Date.now().toString(),
    blockchain,
    wallet_address,
    private_key,
    wallet_type,
    is_active: true,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }
  
  wallets.push(newWallet)
  res.json(newWallet)
})

router.post('/wallets/:id/balance', (req, res) => {
  const { id } = req.params
  const { blockchain, address } = req.body
  
  // Mock balance check - in production, this would query the blockchain
  const mockBalances = {
    'Ethereum': '1.234 ETH',
    'Polygon': '50.123 MATIC',
    'Arbitrum': '0.987 ETH',
    'Optimism': '2.345 ETH',
    'Base': '0.123 ETH',
    'Binance Smart Chain': '100.456 BNB',
    'Avalanche': '75.789 AVAX',
    'Solana': '123.456 SOL'
  }
  
  const balance = mockBalances[blockchain] || '0.000 UNKNOWN'
  
  const wallet = wallets.find(w => w.id === id)
  if (wallet) {
    wallet.balance = balance
  }
  
  res.json({ balance })
})

router.put('/wallets/:id/toggle', (req, res) => {
  const { id } = req.params
  const { is_active } = req.body
  
  const wallet = wallets.find(w => w.id === id)
  if (!wallet) {
    return res.status(404).json({ error: 'Wallet not found' })
  }
  
  wallet.is_active = is_active
  wallet.updated_at = new Date().toISOString()
  
  res.json(wallet)
})

router.delete('/wallets/:id', (req, res) => {
  const { id } = req.params
  wallets = wallets.filter(w => w.id !== id)
  res.json({ success: true })
})

// Channels Routes
router.get('/channels', (req, res) => {
  res.json(channels)
})

router.post('/channels', (req, res) => {
  const { name, description, channel_type, max_adult_score, platforms, tags } = req.body
  
  const newChannel = {
    id: Date.now().toString(),
    name,
    description,
    channel_type,
    is_active: true,
    max_adult_score,
    platforms,
    tags,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }
  
  channels.push(newChannel)
  res.json(newChannel)
})

router.put('/channels/:id', (req, res) => {
  const { id } = req.params
  const { name, description, channel_type, max_adult_score } = req.body
  
  const channel = channels.find(c => c.id === id)
  if (!channel) {
    return res.status(404).json({ error: 'Channel not found' })
  }
  
  channel.name = name
  channel.description = description
  channel.channel_type = channel_type
  channel.max_adult_score = max_adult_score
  channel.updated_at = new Date().toISOString()
  
  res.json(channel)
})

router.put('/channels/:id/toggle', (req, res) => {
  const { id } = req.params
  const { is_active } = req.body
  
  const channel = channels.find(c => c.id === id)
  if (!channel) {
    return res.status(404).json({ error: 'Channel not found' })
  }
  
  channel.is_active = is_active
  channel.updated_at = new Date().toISOString()
  
  res.json(channel)
})

router.delete('/channels/:id', (req, res) => {
  const { id } = req.params
  channels = channels.filter(c => c.id !== id)
  res.json({ success: true })
})

// System Configs Routes
router.get('/system-configs', (req, res) => {
  res.json(systemConfigs)
})

router.put('/system-configs/:id', (req, res) => {
  const { id } = req.params
  const { config_value } = req.body
  
  const config = systemConfigs.find(c => c.id === id)
  if (!config) {
    return res.status(404).json({ error: 'Configuration not found' })
  }
  
  config.config_value = config_value
  config.updated_at = new Date().toISOString()
  
  res.json(config)
})

// System Status Route
router.get('/system-status', (req, res) => {
  // Mock system status check
  const status = {
    healthy: true,
    message: 'All systems operational',
    issues: []
  }
  
  // Check for potential issues
  if (apiKeys.filter(k => k.is_active).length === 0) {
    status.healthy = false
    status.message = 'Configuration issues detected'
    status.issues.push('No active API keys configured')
  }
  
  if (channels.filter(c => c.is_active).length === 0) {
    status.healthy = false
    status.message = 'Configuration issues detected'
    status.issues.push('No active channels configured')
  }
  
  if (status.issues.length === 0) {
    status.message = 'All systems operational'
  }
  
  res.json(status)
})

export default router