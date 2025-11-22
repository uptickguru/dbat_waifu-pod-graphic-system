import { useState, useEffect } from 'react'
import { Zap, RefreshCw, Save, Activity, Clock, DollarSign, Power, PowerOff } from 'lucide-react'
import { API_BASE_URL } from '../config/api'

interface GPUResource {
  id: string
  name: string
  gpu_type: string
  memory_gb: number
  cuda_cores: number
  cost_per_hour: number
  is_active: boolean
  is_idle: boolean
  current_job_id?: string
  temperature: number
  power_usage: number
  memory_usage: number
  last_heartbeat: string
  location: string
  ip_address: string
  created_at: string
  updated_at: string
}

interface GPUJob {
  id: string
  gpu_id: string
  job_type: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress: number
  started_at: string
  estimated_completion: string
}

export const GpuManager = () => {
  const [gpus, setGpus] = useState<GPUResource[]>([])
  const [jobs, setJobs] = useState<GPUJob[]>([])
  const [loading, setLoading] = useState(true)
  const [autoRefresh, setAutoRefresh] = useState(true)
  const [selectedGpu, setSelectedGpu] = useState<string | null>(null)

  useEffect(() => {
    fetchGpuResources()
    fetchGpuJobs()
    
    if (autoRefresh) {
      const interval = setInterval(() => {
        fetchGpuResources()
        fetchGpuJobs()
      }, 5000)
      return () => clearInterval(interval)
    }
  }, [autoRefresh])

  const fetchGpuResources = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/gpu-resources`)
      if (response.ok) {
        const data = await response.json()
        setGpus(data)
      }
    } catch (error) {
      console.error('Failed to fetch GPU resources:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchGpuJobs = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/gpu-jobs`)
      if (response.ok) {
        const data = await response.json()
        setJobs(data)
      }
    } catch (error) {
      console.error('Failed to fetch GPU jobs:', error)
    }
  }

  const toggleGpuStatus = async (gpuId: string, currentStatus: boolean) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/gpu-resources/${gpuId}/toggle`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_active: !currentStatus })
      })

      if (response.ok) {
        fetchGpuResources()
      }
    } catch (error) {
      console.error('Failed to toggle GPU status:', error)
    }
  }

  const getStatusColor = (gpu: GPUResource) => {
    if (!gpu.is_active) return 'bg-gray-500'
    if (gpu.is_idle) return 'bg-green-500'
    return 'bg-blue-500'
  }

  const getStatusText = (gpu: GPUResource) => {
    if (!gpu.is_active) return 'Offline'
    if (gpu.is_idle) return 'Idle'
    return 'Working'
  }

  const getTemperatureColor = (temp: number) => {
    if (temp >= 80) return 'text-red-600'
    if (temp >= 70) return 'text-yellow-600'
    return 'text-green-600'
  }

  const formatUptime = (lastHeartbeat: string) => {
    const now = new Date()
    const heartbeat = new Date(lastHeartbeat)
    const diffMs = now.getTime() - heartbeat.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    
    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    const diffHours = Math.floor(diffMins / 60)
    if (diffHours < 24) return `${diffHours}h ago`
    const diffDays = Math.floor(diffHours / 24)
    return `${diffDays}d ago`
  }

  const getCurrentJob = (gpuId: string) => {
    return jobs.find(job => job.gpu_id === gpuId && job.status === 'running')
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
          <h2 className="text-2xl font-bold text-gray-900">GPU Resource Management</h2>
          <p className="text-gray-600">Monitor and manage your distributed GPU resources</p>
        </div>
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="text-purple-600 focus:ring-purple-500"
            />
            <span className="text-sm text-gray-600">Auto-refresh (5s)</span>
          </label>
          <button
            onClick={() => {
              fetchGpuResources()
              fetchGpuJobs()
            }}
            className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 flex items-center gap-2"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 mb-8">
        <div className="bg-white p-4 rounded-lg border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Total GPUs</p>
              <p className="text-2xl font-bold text-gray-900">{gpus.length}</p>
            </div>
            <Zap className="h-8 w-8 text-purple-500" />
          </div>
        </div>
        
        <div className="bg-white p-4 rounded-lg border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Active GPUs</p>
              <p className="text-2xl font-bold text-green-600">{gpus.filter(g => g.is_active).length}</p>
            </div>
            <Power className="h-8 w-8 text-green-500" />
          </div>
        </div>
        
        <div className="bg-white p-4 rounded-lg border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Idle GPUs</p>
              <p className="text-2xl font-bold text-blue-600">{gpus.filter(g => g.is_active && g.is_idle).length}</p>
            </div>
            <Clock className="h-8 w-8 text-blue-500" />
          </div>
        </div>
        
        <div className="bg-white p-4 rounded-lg border border-gray-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Active Jobs</p>
              <p className="text-2xl font-bold text-orange-600">{jobs.filter(j => j.status === 'running').length}</p>
            </div>
            <Activity className="h-8 w-8 text-orange-500" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div>
          <h3 className="text-lg font-semibold text-gray-900 mb-4">GPU Resources</h3>
          <div className="space-y-4">
            {gpus.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <Zap className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                <p>No GPU resources configured</p>
              </div>
            ) : (
              gpus.map((gpu) => (
                <div 
                  key={gpu.id} 
                  className={`border rounded-lg p-4 cursor-pointer transition-all ${
                    selectedGpu === gpu.id ? 'border-purple-500 bg-purple-50' : 'border-gray-200 hover:shadow-md'
                  }`}
                  onClick={() => setSelectedGpu(selectedGpu === gpu.id ? null : gpu.id)}
                >
                  <div className="flex justify-between items-start mb-3">
                    <div>
                      <h4 className="font-semibold text-gray-900">{gpu.name}</h4>
                      <p className="text-sm text-gray-600">{gpu.gpu_type}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`w-3 h-3 rounded-full ${getStatusColor(gpu)}`}></span>
                      <span className="text-sm text-gray-600">{getStatusText(gpu)}</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4 mb-3">
                    <div>
                      <p className="text-xs text-gray-500">Memory</p>
                      <p className="text-sm font-medium">{gpu.memory_gb} GB</p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">CUDA Cores</p>
                      <p className="text-sm font-medium">{gpu.cuda_cores.toLocaleString()}</p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">Temperature</p>
                      <p className={`text-sm font-medium ${getTemperatureColor(gpu.temperature)}`}>
                        {gpu.temperature}°C
                      </p>
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">Power</p>
                      <p className="text-sm font-medium">{gpu.power_usage}W</p>
                    </div>
                  </div>

                  <div className="mb-3">
                    <p className="text-xs text-gray-500 mb-1">Memory Usage</p>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        className="bg-blue-500 h-2 rounded-full"
                        style={{ width: `${gpu.memory_usage}%` }}
                      />
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{gpu.memory_usage}% used</p>
                  </div>

                  <div className="flex justify-between items-center">
                    <div className="text-xs text-gray-500">
                      <p>Location: {gpu.location}</p>
                      <p>IP: {gpu.ip_address}</p>
                      <p>Last seen: {formatUptime(gpu.last_heartbeat)}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium text-gray-900">
                        ${gpu.cost_per_hour}/hr
                      </span>
                      <button
                        onClick={(e) => {
                          e.stopPropagation()
                          toggleGpuStatus(gpu.id, gpu.is_active)
                        }}
                        className={`p-1 rounded ${
                          gpu.is_active 
                            ? 'text-red-500 hover:text-red-700' 
                            : 'text-green-500 hover:text-green-700'
                        }`}
                      >
                        {gpu.is_active ? <PowerOff className="h-4 w-4" /> : <Power className="h-4 w-4" />}
                      </button>
                    </div>
                  </div>

                  {selectedGpu === gpu.id && (
                    <div className="mt-4 pt-4 border-t">
                      {getCurrentJob(gpu.id) ? (
                        <div className="bg-blue-50 p-3 rounded">
                          <h5 className="font-medium text-blue-900 mb-2">Current Job</h5>
                          <div className="space-y-1 text-sm">
                            <p><span className="text-gray-600">Type:</span> {getCurrentJob(gpu.id)?.job_type}</p>
                            <p><span className="text-gray-600">Progress:</span> {getCurrentJob(gpu.id)?.progress}%</p>
                            <p><span className="text-gray-600">Started:</span> {new Date(getCurrentJob(gpu.id)?.started_at || '').toLocaleTimeString()}</p>
                            <p><span className="text-gray-600">ETA:</span> {getCurrentJob(gpu.id)?.estimated_completion}</p>
                          </div>
                        </div>
                      ) : (
                        <p className="text-sm text-gray-500 text-center">No active job</p>
                      )}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div>
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Active Jobs</h3>
          <div className="space-y-3">
            {jobs.filter(j => j.status === 'running').length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <Activity className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                <p>No active jobs</p>
              </div>
            ) : (
              jobs.filter(j => j.status === 'running').map((job) => (
                <div key={job.id} className="border border-gray-200 rounded-lg p-3">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h4 className="font-medium text-gray-900">{job.job_type}</h4>
                      <p className="text-sm text-gray-600">GPU: {gpus.find(g => g.id === job.gpu_id)?.name}</p>
                    </div>
                    <span className="px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded-full">
                      {job.status}
                    </span>
                  </div>
                  
                  <div className="mb-2">
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-600">Progress</span>
                      <span className="font-medium">{job.progress}%</span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div 
                        className="bg-blue-500 h-2 rounded-full"
                        style={{ width: `${job.progress}%` }}
                      />
                    </div>
                  </div>

                  <div className="text-xs text-gray-500">
                    <p>Started: {new Date(job.started_at).toLocaleTimeString()}</p>
                    <p>ETA: {job.estimated_completion}</p>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}