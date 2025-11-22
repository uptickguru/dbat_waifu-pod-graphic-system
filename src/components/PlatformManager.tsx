import { useState, useEffect } from 'react'
import { Rocket, Settings, RefreshCw, Save, TestTube, Eye, EyeOff } from 'lucide-react'
import { API_BASE_URL } from '../config/api'

interface Platform {
  id: string
  name: string
  api_endpoint: string
  api_key_id: string
  is_active: boolean
  rate_limit: number
  daily_quota: number
  used_quota: number
  last_success: string
  last_error: string
  config: Record<string, any>
  created_at: string
  updated_at: string
}

const PLATFORMS = [
  'OnlyFans', 'Fansly', 'LoyalFans', 'FourthWall',
  'Instagram', 'Facebook', 'X (Twitter)', 'Etsy', 'Shutterstock'
]

export const PlatformManager = () => {
  const [platforms, setPlatforms] = useState<Platform[]>([])
  const [loading, setLoading] = useState(true)
  const [testingConnection, setTestingConnection] = useState<string | null>(null)
  const [showConfigs, setShowConfigs] = useState<{[key: string]: boolean}>({})

  useEffect(() => {
    fetchPlatforms()
  }, [])

  const fetchPlatforms = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/platforms`)
      if (response.ok) {
        const data = await response.json()
        setPlatforms(data)
      }
    } catch (error) {
      console.error('Failed to fetch platforms:', error)
    } finally {
      setLoading(false)
    }
  }

  const testConnection = async (platformId: string) => {
    setTestingConnection(platformId)
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/platforms/${platformId}/test`, {
        method: 'POST'
      })
      
      const result = await response.json()
      if (result.success) {
        alert('Connection test successful!')
      } else {
        alert(`Connection test failed: ${result.error}`)
      }
    } catch (error) {
      alert('Connection test failed: Network error')
    } finally {
      setTestingConnection(null)
    }
  }

  const togglePlatformStatus = async (platformId: string, currentStatus: boolean) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/platforms/${platformId}/toggle`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_active: !currentStatus })
      })

      if (response.ok) {
        fetchPlatforms()
      }
    } catch (error) {
      console.error('Failed to toggle platform status:', error)
    }
  }

  const updatePlatformConfig = async (platformId: string, config: Record<string, any>) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/platforms/${platformId}/config`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ config })
      })

      if (response.ok) {
        fetchPlatforms()
        alert('Configuration updated successfully!')
      }
    } catch (error) {
      console.error('Failed to update platform config:', error)
    }
  }

  const getQuotaPercentage = (used: number, total: number) => {
    return total > 0 ? Math.round((used / total) * 100) : 0
  }

  const getQuotaColor = (percentage: number) => {
    if (percentage >= 90) return 'bg-red-500'
    if (percentage >= 70) return 'bg-yellow-500'
    return 'bg-green-500'
  }

  const toggleConfigVisibility = (platformId: string) => {
    setShowConfigs(prev => ({
      ...prev,
      [platformId]: !prev[platformId]
    }))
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
          <h2 className="text-2xl font-bold text-gray-900">Platform Management</h2>
          <p className="text-gray-600">Configure and monitor your content distribution platforms</p>
        </div>
        <button
          onClick={fetchPlatforms}
          className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 flex items-center gap-2"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      <div className="space-y-4">
        {platforms.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <Rocket className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>No platforms configured yet</p>
            <p className="text-sm">Platforms are automatically configured when you set up API keys</p>
          </div>
        ) : (
          platforms.map((platform) => (
            <div key={platform.id} className="border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-lg font-semibold text-gray-900">{platform.name}</h3>
                  <p className="text-sm text-gray-600">{platform.api_endpoint}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-1 text-xs rounded-full ${
                    platform.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                  }`}>
                    {platform.is_active ? 'Active' : 'Inactive'}
                  </span>
                  <button
                    onClick={() => togglePlatformStatus(platform.id, platform.is_active)}
                    className={`px-3 py-1 text-xs rounded ${
                      platform.is_active 
                        ? 'bg-red-100 text-red-700 hover:bg-red-200' 
                        : 'bg-green-100 text-green-700 hover:bg-green-200'
                    }`}
                  >
                    {platform.is_active ? 'Disable' : 'Enable'}
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-600">Daily Quota</span>
                    <span className="font-medium">{platform.used_quota} / {platform.daily_quota}</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className={`h-2 rounded-full ${getQuotaColor(getQuotaPercentage(platform.used_quota, platform.daily_quota))}`}
                      style={{ width: `${getQuotaPercentage(platform.used_quota, platform.daily_quota)}%` }}
                    />
                  </div>
                  <p className="text-xs text-gray-500 mt-1">
                    {getQuotaPercentage(platform.used_quota, platform.daily_quota)}% used
                  </p>
                </div>

                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-gray-600">Rate Limit</span>
                    <span className="font-medium">{platform.rate_limit}/min</span>
                  </div>
                  <div className="text-xs text-gray-500">
                    API calls per minute
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-between mb-3">
                <div className="text-sm">
                  <span className="text-gray-600">Last Success: </span>
                  <span className={platform.last_success ? 'text-green-600' : 'text-gray-400'}>
                    {platform.last_success ? new Date(platform.last_success).toLocaleString() : 'Never'}
                  </span>
                </div>
                <div className="text-sm">
                  <span className="text-gray-600">Last Error: </span>
                  <span className={platform.last_error ? 'text-red-600' : 'text-gray-400'}>
                    {platform.last_error ? new Date(platform.last_error).toLocaleString() : 'None'}
                  </span>
                </div>
              </div>

              <div className="border-t pt-3">
                <div className="flex justify-between items-center mb-2">
                  <h4 className="text-sm font-medium text-gray-700">Configuration</h4>
                  <button
                    onClick={() => toggleConfigVisibility(platform.id)}
                    className="p-1 text-gray-500 hover:text-gray-700"
                  >
                    {showConfigs[platform.id] ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
                
                {showConfigs[platform.id] && (
                  <div className="bg-gray-50 p-3 rounded mb-3">
                    <pre className="text-xs text-gray-600 overflow-x-auto">
                      {JSON.stringify(platform.config, null, 2)}
                    </pre>
                  </div>
                )}

                <div className="flex gap-2">
                  <button
                    onClick={() => testConnection(platform.id)}
                    disabled={testingConnection === platform.id}
                    className="bg-blue-600 text-white px-3 py-1 rounded text-sm hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
                  >
                    {testingConnection === platform.id ? (
                      <RefreshCw className="h-3 w-3 animate-spin" />
                    ) : (
                      <TestTube className="h-3 w-3" />
                    )}
                    Test Connection
                  </button>
                  <button
                    onClick={() => {
                      const newConfig = prompt('Enter new configuration (JSON):', JSON.stringify(platform.config, null, 2))
                      if (newConfig) {
                        try {
                          const parsed = JSON.parse(newConfig)
                          updatePlatformConfig(platform.id, parsed)
                        } catch (error) {
                          alert('Invalid JSON format')
                        }
                      }
                    }}
                    className="bg-gray-600 text-white px-3 py-1 rounded text-sm hover:bg-gray-700 flex items-center gap-2"
                  >
                    <Settings className="h-3 w-3" />
                    Edit Config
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