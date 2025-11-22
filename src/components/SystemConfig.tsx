import { useState, useEffect } from 'react'
import { Settings, Save, RefreshCw, AlertTriangle, CheckCircle } from 'lucide-react'
import { API_BASE_URL } from '../config/api'

interface SystemConfig {
  id: string
  config_key: string
  config_value: any
  config_type: 'string' | 'number' | 'boolean' | 'json'
  description: string
  is_encrypted: boolean
  created_at: string
  updated_at: string
}

const SYSTEM_CONFIG_CATEGORIES = {
  'Image Generation': [
    'sdxl_model_path',
    'default_image_size',
    'batch_size',
    'generation_timeout',
    'quality_threshold'
  ],
  'Content Filtering': [
    'adult_content_threshold',
    'distortion_threshold',
    'technical_quality_threshold',
    'aesthetic_score_threshold'
  ],
  'GPU Management': [
    'gpu_idle_timeout',
    'max_concurrent_jobs',
    'gpu_cost_optimization',
    'auto_scaling_enabled'
  ],
  'Platform Integration': [
    'rate_limit_delay',
    'retry_attempts',
    'platform_timeout',
    'batch_upload_size'
  ],
  'NFT Settings': [
    'nft_default_price',
    'nft_royalty_percentage',
    'nft_blockchain_preference',
    'auto_nft_minting'
  ],
  'System Settings': [
    'log_level',
    'backup_interval',
    'cleanup_interval',
    'max_storage_gb'
  ]
}

export const SystemConfig = () => {
  const [configs, setConfigs] = useState<SystemConfig[]>([])
  const [loading, setLoading] = useState(true)
  const [editingConfig, setEditingConfig] = useState<string | null>(null)
  const [editValue, setEditValue] = useState<any>('')
  const [systemStatus, setSystemStatus] = useState<{
    healthy: boolean
    message: string
    issues: string[]
  } | null>(null)

  useEffect(() => {
    fetchSystemConfigs()
    fetchSystemStatus()
  }, [])

  const fetchSystemConfigs = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/system-configs`)
      if (response.ok) {
        const data = await response.json()
        setConfigs(data)
      }
    } catch (error) {
      console.error('Failed to fetch system configs:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchSystemStatus = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/system-status`)
      if (response.ok) {
        const data = await response.json()
        setSystemStatus(data)
      }
    } catch (error) {
      console.error('Failed to fetch system status:', error)
    }
  }

  const updateConfig = async (configId: string, newValue: any) => {
    try {
      const config = configs.find(c => c.id === configId)
      if (!config) return

      let parsedValue = newValue
      if (config.config_type === 'number') {
        parsedValue = parseFloat(newValue)
      } else if (config.config_type === 'boolean') {
        parsedValue = newValue === 'true' || newValue === true
      } else if (config.config_type === 'json') {
        try {
          parsedValue = JSON.parse(newValue)
        } catch (error) {
          alert('Invalid JSON format')
          return
        }
      }

      const response = await fetch(`${API_BASE_URL}/api/admin/system-configs/${configId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ config_value: parsedValue })
      })

      if (response.ok) {
        setEditingConfig(null)
        fetchSystemConfigs()
        alert('Configuration updated successfully!')
      }
    } catch (error) {
      console.error('Failed to update config:', error)
      alert('Failed to update configuration')
    }
  }

  const startEditing = (config: SystemConfig) => {
    setEditingConfig(config.id)
    setEditValue(
      config.config_type === 'json' 
        ? JSON.stringify(config.config_value, null, 2)
        : String(config.config_value)
    )
  }

  const cancelEditing = () => {
    setEditingConfig(null)
    setEditValue('')
  }

  const getConfigValueDisplay = (config: SystemConfig) => {
    if (config.is_encrypted) {
      return '••••••••'
    }
    
    if (config.config_type === 'json') {
      return JSON.stringify(config.config_value)
    }
    
    return String(config.config_value)
  }

  const getCategoryConfigs = (category: string) => {
    const keys = SYSTEM_CONFIG_CATEGORIES[category as keyof typeof SYSTEM_CONFIG_CATEGORIES]
    return configs.filter(config => keys.includes(config.config_key))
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
          <h2 className="text-2xl font-bold text-gray-900">System Configuration</h2>
          <p className="text-gray-600">Manage your waifu empire system settings</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={fetchSystemStatus}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center gap-2"
          >
            <RefreshCw className="h-4 w-4" />
            Check Status
          </button>
          <button
            onClick={fetchSystemConfigs}
            className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 flex items-center gap-2"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </div>
      </div>

      {systemStatus && (
        <div className={`mb-6 p-4 rounded-lg border ${
          systemStatus.healthy 
            ? 'bg-green-50 border-green-200' 
            : 'bg-red-50 border-red-200'
        }`}>
          <div className="flex items-center gap-3">
            {systemStatus.healthy ? (
              <CheckCircle className="h-6 w-6 text-green-600" />
            ) : (
              <AlertTriangle className="h-6 w-6 text-red-600" />
            )}
            <div>
              <h3 className={`font-semibold ${
                systemStatus.healthy ? 'text-green-900' : 'text-red-900'
              }`}>
                System Status: {systemStatus.healthy ? 'Healthy' : 'Issues Detected'}
              </h3>
              <p className={`text-sm ${
                systemStatus.healthy ? 'text-green-700' : 'text-red-700'
              }`}>
                {systemStatus.message}
              </p>
              {systemStatus.issues.length > 0 && (
                <ul className="mt-2 text-sm text-red-700 list-disc list-inside">
                  {systemStatus.issues.map((issue, index) => (
                    <li key={index}>{issue}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="space-y-8">
        {Object.keys(SYSTEM_CONFIG_CATEGORIES).map((category) => {
          const categoryConfigs = getCategoryConfigs(category)
          if (categoryConfigs.length === 0) return null

          return (
            <div key={category} className="border border-gray-200 rounded-lg">
              <div className="bg-gray-50 px-4 py-3 border-b border-gray-200">
                <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <Settings className="h-5 w-5" />
                  {category}
                </h3>
              </div>
              
              <div className="p-4 space-y-4">
                {categoryConfigs.map((config) => (
                  <div key={config.id} className="border-b border-gray-100 pb-4 last:border-b-0 last:pb-0">
                    <div className="flex justify-between items-start mb-2">
                      <div className="flex-1">
                        <h4 className="font-medium text-gray-900">{config.config_key}</h4>
                        <p className="text-sm text-gray-600">{config.description}</p>
                      </div>
                      <div className="flex items-center gap-2 ml-4">
                        {config.is_encrypted && (
                          <span className="px-2 py-1 text-xs bg-yellow-100 text-yellow-800 rounded-full">
                            Encrypted
                          </span>
                        )}
                        <span className="px-2 py-1 text-xs bg-gray-100 text-gray-800 rounded-full">
                          {config.config_type}
                        </span>
                      </div>
                    </div>

                    {editingConfig === config.id ? (
                      <div className="space-y-2">
                        {config.config_type === 'boolean' ? (
                          <select
                            value={String(editValue)}
                            onChange={(e) => setEditValue(e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                          >
                            <option value="true">True</option>
                            <option value="false">False</option>
                          </select>
                        ) : config.config_type === 'json' ? (
                          <textarea
                            value={editValue}
                            onChange={(e) => setEditValue(e.target.value)}
                            rows={4}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500 font-mono text-sm"
                          />
                        ) : (
                          <input
                            type={config.config_type === 'number' ? 'number' : 'text'}
                            value={editValue}
                            onChange={(e) => setEditValue(e.target.value)}
                            className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                          />
                        )}
                        
                        <div className="flex gap-2">
                          <button
                            onClick={() => updateConfig(config.id, editValue)}
                            className="bg-green-600 text-white px-3 py-1 rounded text-sm hover:bg-green-700 flex items-center gap-2"
                          >
                            <Save className="h-3 w-3" />
                            Save
                          </button>
                          <button
                            onClick={cancelEditing}
                            className="bg-gray-500 text-white px-3 py-1 rounded text-sm hover:bg-gray-600"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="flex justify-between items-center">
                        <div className="flex-1">
                          <p className="text-sm font-mono bg-gray-100 px-3 py-2 rounded">
                            {getConfigValueDisplay(config)}
                          </p>
                          <p className="text-xs text-gray-500 mt-1">
                            Updated: {new Date(config.updated_at).toLocaleString()}
                          </p>
                        </div>
                        <button
                          onClick={() => startEditing(config)}
                          className="bg-purple-600 text-white px-3 py-1 rounded text-sm hover:bg-purple-700 ml-4"
                        >
                          Edit
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )
        })}
      </div>

      <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <h3 className="text-lg font-semibold text-blue-900 mb-2">Configuration Tips</h3>
        <ul className="text-sm text-blue-800 space-y-1">
          <li>• Changes take effect immediately for most settings</li>
          <li>• Encrypted values are stored securely and cannot be viewed</li>
          <li>• JSON configurations must be valid JSON format</li>
          <li>• Use the system status check to verify your configuration</li>
          <li>• Adult content threshold of 0.03 is recommended for family-safe channels</li>
        </ul>
      </div>
    </div>
  )
}