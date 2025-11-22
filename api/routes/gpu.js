import express from 'express'
const router = express.Router()

// Mock GPU data
let gpuResources = [
  {
    id: '1',
    name: 'RTX 2060-1',
    gpu_type: 'RTX 2060',
    memory_gb: 6,
    cuda_cores: 1920,
    cost_per_hour: 0.50,
    is_active: true,
    is_idle: true,
    current_job_id: null,
    temperature: 65,
    power_usage: 160,
    memory_usage: 45,
    last_heartbeat: new Date().toISOString(),
    location: 'datacenter-us-east-1',
    ip_address: '192.168.1.100',
    created_at: '2024-01-01T00:00:00Z',
    updated_at: new Date().toISOString()
  },
  {
    id: '2',
    name: 'A5000-1',
    gpu_type: 'RTX A5000',
    memory_gb: 24,
    cuda_cores: 8192,
    cost_per_hour: 1.20,
    is_active: true,
    is_idle: false,
    current_job_id: 'job-123',
    temperature: 72,
    power_usage: 230,
    memory_usage: 78,
    last_heartbeat: new Date().toISOString(),
    location: 'datacenter-us-west-1',
    ip_address: '192.168.2.100',
    created_at: '2024-01-01T00:00:00Z',
    updated_at: new Date().toISOString()
  },
  {
    id: '3',
    name: 'A100-1',
    gpu_type: 'A100',
    memory_gb: 40,
    cuda_cores: 6912,
    cost_per_hour: 2.50,
    is_active: true,
    is_idle: true,
    current_job_id: null,
    temperature: 68,
    power_usage: 250,
    memory_usage: 25,
    last_heartbeat: new Date().toISOString(),
    location: 'datacenter-eu-central-1',
    ip_address: '192.168.3.100',
    created_at: '2024-01-01T00:00:00Z',
    updated_at: new Date().toISOString()
  }
]

let gpuJobs = [
  {
    id: 'job-123',
    gpu_id: '2',
    job_type: 'waifu_generation',
    status: 'running',
    progress: 65,
    started_at: new Date(Date.now() - 30 * 60 * 1000).toISOString(), // 30 minutes ago
    estimated_completion: '15 minutes'
  },
  {
    id: 'job-124',
    gpu_id: '1',
    job_type: 'image_grading',
    status: 'pending',
    progress: 0,
    started_at: new Date().toISOString(),
    estimated_completion: '5 minutes'
  }
]

// GPU Resources Routes
router.get('/gpu-resources', (req, res) => {
  res.json(gpuResources)
})

router.put('/gpu-resources/:id/toggle', (req, res) => {
  const { id } = req.params
  const { is_active } = req.body
  
  const gpu = gpuResources.find(g => g.id === id)
  if (!gpu) {
    return res.status(404).json({ error: 'GPU resource not found' })
  }
  
  gpu.is_active = is_active
  gpu.updated_at = new Date().toISOString()
  
  res.json(gpu)
})

router.get('/gpu-jobs', (req, res) => {
  res.json(gpuJobs)
})

router.post('/gpu-jobs', (req, res) => {
  const { gpu_id, job_type } = req.body
  
  const newJob = {
    id: `job-${Date.now()}`,
    gpu_id,
    job_type,
    status: 'pending',
    progress: 0,
    started_at: new Date().toISOString(),
    estimated_completion: 'Calculating...'
  }
  
  gpuJobs.push(newJob)
  
  // Update GPU status
  const gpu = gpuResources.find(g => g.id === gpu_id)
  if (gpu) {
    gpu.is_idle = false
    gpu.current_job_id = newJob.id
    gpu.updated_at = new Date().toISOString()
  }
  
  res.json(newJob)
})

router.put('/gpu-jobs/:id/progress', (req, res) => {
  const { id } = req.params
  const { progress, status } = req.body
  
  const job = gpuJobs.find(j => j.id === id)
  if (!job) {
    return res.status(404).json({ error: 'Job not found' })
  }
  
  job.progress = progress
  job.status = status
  
  if (status === 'completed' || status === 'failed') {
    // Update GPU status
    const gpu = gpuResources.find(g => g.id === job.gpu_id)
    if (gpu) {
      gpu.is_idle = true
      gpu.current_job_id = null
      gpu.updated_at = new Date().toISOString()
    }
  }
  
  res.json(job)
})

// Simulate GPU status updates (in production, this would come from actual GPU monitoring)
setInterval(() => {
  gpuResources.forEach(gpu => {
    // Simulate temperature fluctuations
    const tempChange = (Math.random() - 0.5) * 2
    gpu.temperature = Math.max(40, Math.min(85, gpu.temperature + tempChange))
    
    // Simulate power usage fluctuations
    const powerChange = (Math.random() - 0.5) * 10
    gpu.power_usage = Math.max(100, Math.min(300, gpu.power_usage + powerChange))
    
    // Simulate memory usage changes
    if (gpu.is_idle) {
      gpu.memory_usage = Math.max(10, Math.min(30, gpu.memory_usage + (Math.random() - 0.5) * 5))
    } else {
      gpu.memory_usage = Math.max(50, Math.min(95, gpu.memory_usage + (Math.random() - 0.5) * 3))
    }
    
    gpu.last_heartbeat = new Date().toISOString()
  })
  
  // Update job progress
  gpuJobs.forEach(job => {
    if (job.status === 'running') {
      job.progress = Math.min(100, job.progress + Math.random() * 2)
      
      if (job.progress >= 100) {
        job.status = 'completed'
        job.progress = 100
        
        // Update GPU status
        const gpu = gpuResources.find(g => g.id === job.gpu_id)
        if (gpu) {
          gpu.is_idle = true
          gpu.current_job_id = null
          gpu.updated_at = new Date().toISOString()
        }
      }
    }
  })
}, 5000)

export default router