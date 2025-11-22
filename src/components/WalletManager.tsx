import { useState, useEffect } from 'react'
import { CreditCard, Eye, EyeOff, Save, Trash2, Plus, RefreshCw, Copy, ExternalLink } from 'lucide-react'
import { API_BASE_URL } from '../config/api'

interface Wallet {
  id: string
  blockchain: string
  wallet_address: string
  private_key: string
  wallet_type: 'metamask' | 'walletconnect' | 'ledger' | 'trezor' | 'custom'
  is_active: boolean
  balance?: string
  created_at: string
  updated_at: string
}

const BLOCKCHAINS = [
  'Ethereum',
  'Polygon',
  'Arbitrum',
  'Optimism',
  'Base',
  'Binance Smart Chain',
  'Avalanche',
  'Solana'
]

export const WalletManager = () => {
  const [wallets, setWallets] = useState<Wallet[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddForm, setShowAddForm] = useState(false)
  const [showPrivateKeys, setShowPrivateKeys] = useState<{[key: string]: boolean}>({})
  const [newWallet, setNewWallet] = useState({
    blockchain: '',
    wallet_address: '',
    private_key: '',
    wallet_type: 'metamask' as const
  })

  useEffect(() => {
    fetchWallets()
  }, [])

  const fetchWallets = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/wallets`)
      if (response.ok) {
        const data = await response.json()
        setWallets(data)
      }
    } catch (error) {
      console.error('Failed to fetch wallets:', error)
    } finally {
      setLoading(false)
    }
  }

  const addWallet = async () => {
    if (!newWallet.blockchain || !newWallet.wallet_address || !newWallet.private_key) {
      alert('Please fill in all fields')
      return
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/wallets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newWallet)
      })

      if (response.ok) {
        setNewWallet({ blockchain: '', wallet_address: '', private_key: '', wallet_type: 'metamask' })
        setShowAddForm(false)
        fetchWallets()
      }
    } catch (error) {
      console.error('Failed to add wallet:', error)
    }
  }

  const togglePrivateKeyVisibility = (walletId: string) => {
    setShowPrivateKeys(prev => ({
      ...prev,
      [walletId]: !prev[walletId]
    }))
  }

  const copyToClipboard = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      alert('Copied to clipboard!')
    } catch (error) {
      console.error('Failed to copy:', error)
    }
  }

  const toggleWalletStatus = async (walletId: string, currentStatus: boolean) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/wallets/${walletId}/toggle`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_active: !currentStatus })
      })

      if (response.ok) {
        fetchWallets()
      }
    } catch (error) {
      console.error('Failed to toggle wallet status:', error)
    }
  }

  const deleteWallet = async (walletId: string) => {
    if (!confirm('Are you sure you want to delete this wallet? This action cannot be undone.')) return

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/wallets/${walletId}`, {
        method: 'DELETE'
      })

      if (response.ok) {
        fetchWallets()
      }
    } catch (error) {
      console.error('Failed to delete wallet:', error)
    }
  }

  const checkBalance = async (walletId: string, blockchain: string, address: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/wallets/${walletId}/balance`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ blockchain, address })
      })

      if (response.ok) {
        const data = await response.json()
        setWallets(prev => prev.map(w => 
          w.id === walletId ? { ...w, balance: data.balance } : w
        ))
      }
    } catch (error) {
      console.error('Failed to check balance:', error)
    }
  }

  const getBlockchainExplorer = (blockchain: string, address: string) => {
    const explorers: {[key: string]: string} = {
      'Ethereum': `https://etherscan.io/address/${address}`,
      'Polygon': `https://polygonscan.com/address/${address}`,
      'Arbitrum': `https://arbiscan.io/address/${address}`,
      'Optimism': `https://optimistic.etherscan.io/address/${address}`,
      'Base': `https://basescan.org/address/${address}`,
      'Binance Smart Chain': `https://bscscan.com/address/${address}`,
      'Avalanche': `https://snowtrace.io/address/${address}`,
      'Solana': `https://solscan.io/account/${address}`
    }
    return explorers[blockchain] || '#'
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <RefreshCw className="animate-spin h-8 w-8 text-purple-500" />
      </div>
    )
  }

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Wallet Management</h2>
          <p className="text-gray-600">Manage your cryptocurrency wallets for NFT marketplaces</p>
        </div>
        <button
          onClick={() => setShowAddForm(true)}
          className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 flex items-center gap-2"
        >
          <Plus className="h-4 w-4" />
          Add Wallet
        </button>
      </div>

      {showAddForm && (
        <div className="bg-gray-50 p-4 rounded-lg mb-6">
          <h3 className="text-lg font-semibold mb-4">Add New Wallet</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Blockchain
              </label>
              <select
                value={newWallet.blockchain}
                onChange={(e) => setNewWallet({ ...newWallet, blockchain: e.target.value })}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value="">Select Blockchain</option>
                {BLOCKCHAINS.map(blockchain => (
                  <option key={blockchain} value={blockchain}>{blockchain}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Wallet Type
              </label>
              <select
                value={newWallet.wallet_type}
                onChange={(e) => setNewWallet({ ...newWallet, wallet_type: e.target.value as any })}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value="metamask">MetaMask</option>
                <option value="walletconnect">WalletConnect</option>
                <option value="ledger">Ledger</option>
                <option value="trezor">Trezor</option>
                <option value="custom">Custom</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Wallet Address
              </label>
              <input
                type="text"
                value={newWallet.wallet_address}
                onChange={(e) => setNewWallet({ ...newWallet, wallet_address: e.target.value })}
                placeholder="0x..."
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Private Key (will be encrypted)
              </label>
              <input
                type="text"
                value={newWallet.private_key}
                onChange={(e) => setNewWallet({ ...newWallet, private_key: e.target.value })}
                placeholder="Enter private key"
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>
          </div>
          <div className="flex gap-2">
            <button
              onClick={addWallet}
              className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 flex items-center gap-2"
            >
              <Save className="h-4 w-4" />
              Save Wallet
            </button>
            <button
              onClick={() => setShowAddForm(false)}
              className="bg-gray-500 text-white px-4 py-2 rounded-lg hover:bg-gray-600"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <div className="space-y-4">
        {wallets.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <CreditCard className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>No wallets configured yet</p>
            <p className="text-sm">Click "Add Wallet" to get started</p>
          </div>
        ) : (
          wallets.map((wallet) => (
            <div key={wallet.id} className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-start">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="font-semibold text-gray-900">{wallet.blockchain}</h3>
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      wallet.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                    }`}>
                      {wallet.is_active ? 'Active' : 'Inactive'}
                    </span>
                    <span className="px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded-full">
                      {wallet.wallet_type}
                    </span>
                  </div>
                  
                  <div className="space-y-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-gray-600">Address:</span>
                      <code className="text-xs bg-gray-100 px-2 py-1 rounded flex-1 font-mono">
                        {wallet.wallet_address}
                      </code>
                      <button
                        onClick={() => copyToClipboard(wallet.wallet_address)}
                        className="p-1 text-gray-500 hover:text-gray-700"
                      >
                        <Copy className="h-4 w-4" />
                      </button>
                      <a
                        href={getBlockchainExplorer(wallet.blockchain, wallet.wallet_address)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-1 text-blue-500 hover:text-blue-700"
                      >
                        <ExternalLink className="h-4 w-4" />
                      </a>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-sm text-gray-600">Private Key:</span>
                      <input
                        type={showPrivateKeys[wallet.id] ? 'text' : 'password'}
                        value={wallet.private_key}
                        readOnly
                        className="font-mono text-xs bg-gray-100 px-2 py-1 rounded flex-1"
                      />
                      <button
                        onClick={() => togglePrivateKeyVisibility(wallet.id)}
                        className="p-1 text-gray-500 hover:text-gray-700"
                      >
                        {showPrivateKeys[wallet.id] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </button>
                      <button
                        onClick={() => copyToClipboard(wallet.private_key)}
                        className="p-1 text-gray-500 hover:text-gray-700"
                      >
                        <Copy className="h-4 w-4" />
                      </button>
                    </div>

                    {wallet.balance && (
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-gray-600">Balance:</span>
                        <span className="text-sm font-medium text-green-600">{wallet.balance}</span>
                      </div>
                    )}
                  </div>

                  <p className="text-xs text-gray-500 mt-2">
                    Created: {new Date(wallet.created_at).toLocaleDateString()} | 
                    Updated: {new Date(wallet.updated_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex gap-2 ml-4">
                  <button
                    onClick={() => checkBalance(wallet.id, wallet.blockchain, wallet.wallet_address)}
                    className="px-3 py-1 text-xs bg-blue-100 text-blue-700 hover:bg-blue-200 rounded"
                  >
                    Check Balance
                  </button>
                  <button
                    onClick={() => toggleWalletStatus(wallet.id, wallet.is_active)}
                    className={`px-3 py-1 text-xs rounded ${
                      wallet.is_active 
                        ? 'bg-red-100 text-red-700 hover:bg-red-200' 
                        : 'bg-green-100 text-green-700 hover:bg-green-200'
                    }`}
                  >
                    {wallet.is_active ? 'Disable' : 'Enable'}
                  </button>
                  <button
                    onClick={() => deleteWallet(wallet.id)}
                    className="p-1 text-red-500 hover:text-red-700"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}