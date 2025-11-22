import { useState, useEffect } from 'react'
import { Key, Eye, EyeOff, Save, Trash2, Plus, RefreshCw } from 'lucide-react'
import { API_BASE_URL } from '../config/api'

interface ApiKey {
  id: string
  service: string
  key_name: string
  key_value: string
  is_encrypted: boolean
  created_at: string
  updated_at: string
  is_active: boolean
}

const SERVICES = [
  'OpenAI',
  'Anthropic', 
  'Stability AI',
  'OnlyFans',
  'Fansly',
  'LoyalFans',
  'FourthWall',
  'Instagram',
  'Facebook',
  'X (Twitter)',
  'Etsy',
  'Shutterstock',
  'OpenSea',
  'LooksRare',
  'NATS',
  'n8n',
  'Supabase',
  'SDXL Engine'
]

export const ApiKeyManager = () => {
  const [apiKeys, setApiKeys] = useState<ApiKey[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddForm, setShowAddForm] = useState(false)
  const [showKeyValues, setShowKeyValues] = useState<{[key: string]: boolean}>({})
  const [newKey, setNewKey] = useState({
    service: '',
    key_name: '',
    key_value: ''
  })

  useEffect(() => {
    fetchApiKeys()
  }, [])

  const fetchApiKeys = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/api-keys`)
      if (response.ok) {
        const data = await response.json()
        setApiKeys(data)
      }
    } catch (error) {
      console.error('Failed to fetch API keys:', error)
    } finally {
      setLoading(false)
    }
  }

  const addApiKey = async () => {
    if (!newKey.service || !newKey.key_name || !newKey.key_value) {
      alert('Please fill in all fields')
      return
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/api-keys`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newKey)
      })

      if (response.ok) {
        setNewKey({ service: '', key_name: '', key_value: '' })
        setShowAddForm(false)
        fetchApiKeys()
      }
    } catch (error) {
      console.error('Failed to add API key:', error)
    }
  }

  const toggleKeyVisibility = (keyId: string) => {
    setShowKeyValues(prev => ({
      ...prev,
      [keyId]: !prev[keyId]
    }))
  }

  const toggleKeyStatus = async (keyId: string, currentStatus: boolean) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/api-keys/${keyId}/toggle`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_active: !currentStatus })
      })

      if (response.ok) {
        fetchApiKeys()
      }
    } catch (error) {
      console.error('Failed to toggle key status:', error)
    }
  }

  const deleteApiKey = async (keyId: string) => {
    if (!confirm('Are you sure you want to delete this API key?')) return

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/api-keys/${keyId}`, {
        method: 'DELETE'
      })

      if (response.ok) {
        fetchApiKeys()
      }
    } catch (error) {
      console.error('Failed to delete API key:', error)
    }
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
          <h2 className="text-2xl font-bold text-gray-900">API Key Management</h2>
          <p className="text-gray-600">Manage your API keys for all services</p>
        </div>
        <button
          onClick={() => setShowAddForm(true)}
          className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 flex items-center gap-2"
        >
          <Plus className="h-4 w-4" />
          Add API Key
        </button>
      </div>

      {showAddForm && (
        <div className="bg-gray-50 p-4 rounded-lg mb-6">
          <h3 className="text-lg font-semibold mb-4">Add New API Key</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Service
              </label>
              <select
                value={newKey.service}
                onChange={(e) => setNewKey({ ...newKey, service: e.target.value })}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              >
                <option value="">Select Service</option>
                {SERVICES.map(service => (
                  <option key={service} value={service}>{service}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Key Name
              </label>
              <input
                type="text"
                value={newKey.key_name}
                onChange={(e) => setNewKey({ ...newKey, key_name: e.target.value })}
                placeholder="e.g., Production Key"
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                API Key
              </label>
              <input
                type="text"
                value={newKey.key_value}
                onChange={(e) => setNewKey({ ...newKey, key_value: e.target.value })}
                placeholder="Enter API key"
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>
          </div>
          <div className="flex gap-2">
            <button
              onClick={addApiKey}
              className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 flex items-center gap-2"
            >
              <Save className="h-4 w-4" />
              Save Key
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
        {apiKeys.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <Key className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>No API keys configured yet</p>
            <p className="text-sm">Click "Add API Key" to get started</p>
          </div>
        ) : (
          apiKeys.map((key) => (
            <div key={key.id} className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-start">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className="font-semibold text-gray-900">{key.service}</h3>
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      key.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                    }`}>
                      {key.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </div>
                  <p className="text-sm text-gray-600 mb-2">{key.key_name}</p>
                  <div className="flex items-center gap-2">
                    <input
                      type={showKeyValues[key.id] ? 'text' : 'password'}
                      value={key.key_value}
                      readOnly
                      className="font-mono text-xs bg-gray-100 px-2 py-1 rounded flex-1"
                    />
                    <button
                      onClick={() => toggleKeyVisibility(key.id)}
                      className="p-1 text-gray-500 hover:text-gray-700"
                    >
                      {showKeyValues[key.id] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                  <p className="text-xs text-gray-500 mt-2">
                    Created: {new Date(key.created_at).toLocaleDateString()} | 
                    Updated: {new Date(key.updated_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex gap-2 ml-4">
                  <button
                    onClick={() => toggleKeyStatus(key.id, key.is_active)}
                    className={`px-3 py-1 text-xs rounded ${
                      key.is_active 
                        ? 'bg-red-100 text-red-700 hover:bg-red-200' 
                        : 'bg-green-100 text-green-700 hover:bg-green-200'
                    }`}
                  >
                    {key.is_active ? 'Disable' : 'Enable'}
                  </button>
                  <button
                    onClick={() => deleteApiKey(key.id)}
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