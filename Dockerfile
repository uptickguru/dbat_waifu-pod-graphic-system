# Use Node.js 18 Alpine for smaller image size
FROM node:18-alpine

# Install Python and build tools for any native dependencies
RUN apk add --no-cache python3 py3-pip build-base

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --only=production

# Copy application code
COPY . .

# Build the React frontend
RUN npm run build

# Create non-root user for security
RUN addgroup -g 1001 -S nodejs
RUN adduser -S waifu -u 1001

# Change ownership of the app directory
RUN chown -R waifu:nodejs /app
USER waifu

# Expose port
EXPOSE 3001

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD node -e "require('http').get('http://localhost:3001/api/admin/system-status', (res) => { process.exit(res.statusCode === 200 ? 0 : 1) }).on('error', () => process.exit(1))"

# Start the application
CMD ["node", "api/server.js"]