import { useState, useEffect } from 'react'
import { Card } from '../components/Card'
import { ApiKeyManager } from '../components/ApiKeyManager'
import { WalletManager } from '../components/WalletManager'
import { SystemConfig } from '../components/SystemConfig'
import { ChannelManager } from '../components/ChannelManager'
import { PlatformManager } from '../components/PlatformManager'
import { GpuManager } from '../components/GpuManager'

interface TabProps {
  activeTab: string
  setActiveTab: (tab: string) => void
  tabs: Array<{ id: string; label: string; icon: string }>
}

const TabNavigation = ({ activeTab, setActiveTab, tabs }: TabProps) => (
  <div className="border-b border-gray-200">
    <nav className="-mb-px flex space-x-8">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          onClick={() => setActiveTab(tab.id)}
          className={`
            py-2 px-1 border-b-2 font-medium text-sm whitespace-nowrap
            ${activeTab === tab.id
              ? 'border-purple-500 text-purple-600'
              : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }
          `}
        >
          <span className="mr-2">{tab.icon}</span>
          {tab.label}
        </button>
      ))}
    </nav>
  </div>
)

export default function AdminDashboard() {
  const [activeTab, setActiveTab] = useState('api-keys')
  const [isLoading, setIsLoading] = useState(true)

  const tabs = [
    { id: 'api-keys', label: 'API Keys', icon: '🔑' },
    { id: 'wallets', label: 'Wallets', icon: '💳' },
    { id: 'channels', label: 'Channels', icon: '📺' },
    { id: 'platforms', label: 'Platforms', icon: '🚀' },
    { id: 'gpu', label: 'GPU Resources', icon: '⚡' },
    { id: 'system', label: 'System Config', icon: '⚙️' }
  ]

  useEffect(() => {
    // Simulate loading
    setTimeout(() => setIsLoading(false), 1000)
  }, [])

  const renderTabContent = () => {
    switch (activeTab) {
      case 'api-keys':
        return <ApiKeyManager />
      case 'wallets':
        return <WalletManager />
      case 'channels':
        return <ChannelManager />
      case 'platforms':
        return <PlatformManager />
      case 'gpu':
        return <GpuManager />
      case 'system':
        return <SystemConfig />
      default:
        return <ApiKeyManager />
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-500 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading Admin Dashboard...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="py-6">
            <h1 className="text-3xl font-bold text-gray-900">Waifu Empire Admin</h1>
            <p className="mt-2 text-gray-600">
              Manage your API keys, wallets, channels, and system configuration
            </p>
          </div>
          <TabNavigation activeTab={activeTab} setActiveTab={setActiveTab} tabs={tabs} />
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Card className="bg-white shadow-lg rounded-lg">
          {renderTabContent()}
        </Card>
      </div>
    </div>
  )
}