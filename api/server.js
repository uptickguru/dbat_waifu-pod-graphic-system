import express from 'express'
import cors from 'cors'
import path from 'path'
import { createServer } from 'http'
import { Server } from 'socket.io'
import { fileURLToPath } from 'url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)

const app = express()
const server = createServer(app)
const io = new Server(server, {
  cors: {
    origin: "*",
    methods: ["GET", "POST"]
  }
})

// Middleware
app.use(cors())
app.use(express.json())
app.use(express.static(path.join(__dirname, '../dist')))

// Import routes
import adminRoutes from './routes/admin.js'
import gpuRoutes from './routes/gpu.js'

// Use routes
app.use('/api/admin', adminRoutes)
app.use('/api/gpu', gpuRoutes)

// Socket.io for real-time updates
io.on('connection', (socket) => {
  console.log('Client connected:', socket.id)
  
  socket.on('subscribe_gpu_updates', () => {
    socket.join('gpu_updates')
  })
  
  socket.on('subscribe_job_updates', () => {
    socket.join('job_updates')
  })
  
  socket.on('disconnect', () => {
    console.log('Client disconnected:', socket.id)
  })
})

// Serve React app
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, '../dist/index.html'))
})

const PORT = process.env.PORT || 3001

server.listen(PORT, () => {
  console.log(`🚀 Waifu Empire Server running on port ${PORT}`)
  console.log(`📊 Admin Dashboard: http://localhost:${PORT}`)
})

export { app, io }