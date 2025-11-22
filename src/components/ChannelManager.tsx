import { useState, useEffect } from 'react'
import { Tv, Plus, Edit, Trash2, RefreshCw, Save, X, Eye, EyeOff } from 'lucide-react'
import { API_BASE_URL } from '../config/api'

interface Channel {
  id: string
  name: string
  description: string
  channel_type: 'family' | 'adult' | 'clean' | 'anime'
  is_active: boolean
  max_adult_score: number
  platforms: string[]
  tags: string[]
  created_at: string
  updated_at: string
}

const CHANNEL_TYPES = [
  { value: 'family', label: 'Family Safe', color: 'bg-green-100 text-green-800' },
  { value: 'clean', label: 'Clean Content', color: 'bg-blue-100 text-blue-800' },
  { value: 'anime', label: 'Anime', color: 'bg-purple-100 text-purple-800' },
  { value: 'adult', label: 'Adult Content', color: 'bg-red-100 text-red-800' }
]

const AVAILABLE_PLATFORMS = [
  'OnlyFans', 'Fansly', 'LoyalFans', 'FourthWall', 
  'Instagram', 'Facebook', 'X (Twitter)', 'Etsy', 'Shutterstock'
]

const SAMPLE_TAGS = [
  'waifu', 'anime', 'manga', 'cosplay', 'fantasy', 'fairy', 'wizard', 'magic',
  'latina', 'ethnic', 'curvy', 'fit', 'gothic', 'kawaii', 'neko', 'maid'
]

export const ChannelManager = () => {
  const [channels, setChannels] = useState<Channel[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddForm, setShowAddForm] = useState(false)
  const [editingChannel, setEditingChannel] = useState<Channel | null>(null)
  
  const [newChannel, setNewChannel] = useState({
    name: '',
    description: '',
    channel_type: 'family' as const,
    max_adult_score: 0.03,
    platforms: [] as string[],
    tags: [] as string[]
  })

  useEffect(() => {
    fetchChannels()
  }, [])

  const fetchChannels = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/channels`)
      if (response.ok) {
        const data = await response.json()
        setChannels(data)
      }
    } catch (error) {
      console.error('Failed to fetch channels:', error)
    } finally {
      setLoading(false)
    }
  }

  const addChannel = async () => {
    if (!newChannel.name || !newChannel.description) {
      alert('Please fill in name and description')
      return
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/channels`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newChannel)
      })

      if (response.ok) {
        setNewChannel({
          name: '',
          description: '',
          channel_type: 'family',
          max_adult_score: 0.03,
          platforms: [],
          tags: []
        })
        setShowAddForm(false)
        fetchChannels()
      }
    } catch (error) {
      console.error('Failed to add channel:', error)
    }
  }

  const updateChannel = async () => {
    if (!editingChannel) return

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/channels/${editingChannel.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editingChannel)
      })

      if (response.ok) {
        setEditingChannel(null)
        fetchChannels()
      }
    } catch (error) {
      console.error('Failed to update channel:', error)
    }
  }

  const toggleChannelStatus = async (channelId: string, currentStatus: boolean) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/channels/${channelId}/toggle`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_active: !currentStatus })
      })

      if (response.ok) {
        fetchChannels()
      }
    } catch (error) {
      console.error('Failed to toggle channel status:', error)
    }
  }

  const deleteChannel = async (channelId: string) => {
    if (!confirm('Are you sure you want to delete this channel? This will also remove all associated content.')) return

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/channels/${channelId}`, {
        method: 'DELETE'
      })

      if (response.ok) {
        fetchChannels()
      }
    } catch (error) {
      console.error('Failed to delete channel:', error)
    }
  }

  const togglePlatform = (platform: string, isEditing = false) => {
    if (isEditing && editingChannel) {
      const platforms = editingChannel.platforms.includes(platform)
        ? editingChannel.platforms.filter(p => p !== platform)
        : [...editingChannel.platforms, platform]
      setEditingChannel({ ...editingChannel, platforms })
    } else {
      const platforms = newChannel.platforms.includes(platform)
        ? newChannel.platforms.filter(p => p !== platform)
        : [...newChannel.platforms, platform]
      setNewChannel({ ...newChannel, platforms })
    }
  }

  const toggleTag = (tag: string, isEditing = false) => {
    if (isEditing && editingChannel) {
      const tags = editingChannel.tags.includes(tag)
        ? editingChannel.tags.filter(t => t !== tag)
        : [...editingChannel.tags, tag]
      setEditingChannel({ ...editingChannel, tags })
    } else {
      const tags = newChannel.tags.includes(tag)
        ? newChannel.tags.filter(t => t !== tag)
        : [...newChannel.tags, tag]
      setNewChannel({ ...newChannel, tags })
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
          <h2 className="text-2xl font-bold text-gray-900">Channel Management</h2>
          <p className="text-gray-600">Manage your content distribution channels</p>
        </div>
        <button
          onClick={() => setShowAddForm(true)}
          className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 flex items-center gap-2"
        >
          <Plus className="h-4 w-4" />
          Add Channel
        </button>
      </div>

      {showAddForm && (
        <div className="bg-gray-50 p-4 rounded-lg mb-6">
          <h3 className="text-lg font-semibold mb-4">Add New Channel</h3>
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Channel Name
                </label>
                <input
                  type="text"
                  value={newChannel.name}
                  onChange={(e) => setNewChannel({ ...newChannel, name: e.target.value })}
                  placeholder="e.g., Family Safe Waifus"
                  className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Channel Type
                </label>
                <select
                  value={newChannel.channel_type}
                  onChange={(e) => setNewChannel({ ...newChannel, channel_type: e.target.value as any })}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
                >
                  {CHANNEL_TYPES.map(type => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </select>
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Description
              </label>
              <textarea
                value={newChannel.description}
                onChange={(e) => setNewChannel({ ...newChannel, description: e.target.value })}
                placeholder="Describe this channel's content and target audience"
                rows={3}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Adult Content Score (0.00 - 1.00)
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="1"
                value={newChannel.max_adult_score}
                onChange={(e) => setNewChannel({ ...newChannel, max_adult_score: parseFloat(e.target.value) })}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-purple-500"
              />
              <p className="text-xs text-gray-500 mt-1">
                0.03 = Strict family safe, 0.50 = Moderate, 1.00 = Adult content allowed
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Target Platforms
              </label>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                {AVAILABLE_PLATFORMS.map(platform => (
                  <label key={platform} className="flex items-center">
                    <input
                      type="checkbox"
                      checked={newChannel.platforms.includes(platform)}
                      onChange={() => togglePlatform(platform)}
                      className="mr-2 text-purple-600 focus:ring-purple-500"
                    />
                    <span className="text-sm">{platform}</span>
                  </label>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Content Tags
              </label>
              <div className="grid grid-cols-3 md:grid-cols-4 gap-2">
                {SAMPLE_TAGS.map(tag => (
                  <label key={tag} className="flex items-center">
                    <input
                      type="checkbox"
                      checked={newChannel.tags.includes(tag)}
                      onChange={() => toggleTag(tag)}
                      className="mr-2 text-purple-600 focus:ring-purple-500"
                    />
                    <span className="text-sm">{tag}</span>
                  </label>
                ))}
              </div>
            </div>
          </div>
          
          <div className="flex gap-2 mt-6">
            <button
              onClick={addChannel}
              className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 flex items-center gap-2"
            >
              <Save className="h-4 w-4" />
              Create Channel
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

      {editingChannel && (
        <div className="bg-blue-50 p-4 rounded-lg mb-6 border border-blue-200">
          <h3 className="text-lg font-semibold mb-4">Edit Channel: {editingChannel.name}</h3>
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Channel Name
                </label>
                <input
                  type="text"
                  value={editingChannel.name}
                  onChange={(e) => setEditingChannel({ ...editingChannel, name: e.target.value })}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Channel Type
                </label>
                <select
                  value={editingChannel.channel_type}
                  onChange={(e) => setEditingChannel({ ...editingChannel, channel_type: e.target.value as any })}
                  className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  {CHANNEL_TYPES.map(type => (
                    <option key={type.value} value={type.value}>{type.label}</option>
                  ))}
                </select>
              </div>
            </div>
            
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Description
              </label>
              <textarea
                value={editingChannel.description}
                onChange={(e) => setEditingChannel({ ...editingChannel, description: e.target.value })}
                rows={3}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Adult Content Score
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="1"
                value={editingChannel.max_adult_score}
                onChange={(e) => setEditingChannel({ ...editingChannel, max_adult_score: parseFloat(e.target.value) })}
                className="w-full border border-gray-300 rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div className="flex gap-2">
              <button
                onClick={updateChannel}
                className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center gap-2"
              >
                <Save className="h-4 w-4" />
                Save Changes
              </button>
              <button
                onClick={() => setEditingChannel(null)}
                className="bg-gray-500 text-white px-4 py-2 rounded-lg hover:bg-gray-600 flex items-center gap-2"
              >
                <X className="h-4 w-4" />
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {channels.length === 0 ? (
          <div className="col-span-full text-center py-8 text-gray-500">
            <Tv className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>No channels configured yet</p>
            <p className="text-sm">Click "Add Channel" to get started</p>
          </div>
        ) : (
          channels.map((channel) => (
            <div key={channel.id} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
              <div className="flex justify-between items-start mb-3">
                <h3 className="font-semibold text-gray-900">{channel.name}</h3>
                <div className="flex gap-1">
                  <button
                    onClick={() => setEditingChannel(channel)}
                    className="p-1 text-blue-500 hover:text-blue-700"
                  >
                    <Edit className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => deleteChannel(channel.id)}
                    className="p-1 text-red-500 hover:text-red-700"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="space-y-2 mb-3">
                <div className="flex items-center gap-2">
                  <span className={`px-2 py-1 text-xs rounded-full ${
                    CHANNEL_TYPES.find(t => t.value === channel.channel_type)?.color || 'bg-gray-100 text-gray-800'
                  }`}>
                    {CHANNEL_TYPES.find(t => t.value === channel.channel_type)?.label}
                  </span>
                  <span className={`px-2 py-1 text-xs rounded-full ${
                    channel.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                  }`}>
                    {channel.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                
                <p className="text-sm text-gray-600 line-clamp-2">{channel.description}</p>
                
                <div className="text-xs text-gray-500">
                  <p>Max Adult Score: {channel.max_adult_score}</p>
                  <p>Platforms: {channel.platforms.length}</p>
                  <p>Tags: {channel.tags.length}</p>
                </div>
              </div>

              <div className="flex gap-2">
                <button
                  onClick={() => toggleChannelStatus(channel.id, channel.is_active)}
                  className={`flex-1 px-3 py-1 text-xs rounded ${
                    channel.is_active 
                      ? 'bg-red-100 text-red-700 hover:bg-red-200' 
                      : 'bg-green-100 text-green-700 hover:bg-green-200'
                  }`}
                >
                  {channel.is_active ? 'Disable' : 'Enable'}
                </button>
                <button
                  onClick={() => setEditingChannel(channel)}
                  className="px-3 py-1 text-xs bg-blue-100 text-blue-700 hover:bg-blue-200 rounded"
                >
                  Edit
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}