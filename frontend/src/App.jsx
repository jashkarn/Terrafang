import React, { useState } from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { 
  Shield, Upload, MessageCircle, BarChart3, Bell, 
  History, Menu, X, Zap, Eye, Camera, Home
} from 'lucide-react'
import Landing from './pages/Landing'
import Dashboard from './pages/Dashboard'
import Detection from './pages/Detection'
import LiveMonitor from './pages/LiveMonitor'
import Chatbot from './pages/Chatbot'
import Analytics from './pages/Analytics'
import Alerts from './pages/Alerts'
import IncidentLog from './pages/IncidentLog'

function App() {
  const [launched, setLaunched] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)

  if (!launched) {
    return <Landing onEnter={() => setLaunched(true)} />
  }

  const navItems = [
    { path: '/', icon: Shield, label: 'Dashboard' },
    { path: '/detect', icon: Eye, label: 'Detection' },
    { path: '/live', icon: Camera, label: 'Live CCTV' },
    { path: '/chat', icon: MessageCircle, label: 'Safety Bot' },
    { path: '/analytics', icon: BarChart3, label: 'Analytics' },
    { path: '/alerts', icon: Bell, label: 'Alerts' },
    { path: '/incidents', icon: History, label: 'Incidents' },
  ]

  return (
    <BrowserRouter>
      <div className="flex h-screen overflow-hidden">
        {/* Sidebar */}
        <aside className={`fixed inset-y-0 left-0 z-50 w-72 bg-gray-900/95 backdrop-blur-xl border-r border-gray-800/50 transform transition-transform duration-300 lg:translate-x-0 lg:static lg:inset-auto ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}`}>
          <div className="flex flex-col h-full">
            {/* Logo */}
            <div className="flex items-center gap-3 px-6 py-6 border-b border-gray-800/50">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-green-500 to-green-700 flex items-center justify-center shadow-lg shadow-green-500/20">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M12 2L4 7V12C4 16.5 7.3 20.7 12 22C16.7 20.7 20 16.5 20 12V7L12 2Z" stroke="white" strokeWidth="1.5" fill="rgba(255,255,255,0.1)"/>
                  <path d="M9 10C9 10 10 13 12 15C14 13 15 10 15 10" stroke="white" strokeWidth="2" strokeLinecap="round"/>
                  <circle cx="9" cy="10" r="1" fill="white"/>
                  <circle cx="15" cy="10" r="1" fill="white"/>
                </svg>
              </div>
              <div>
                <h1 className="text-lg font-bold text-white">Terrafang</h1>
                <p className="text-xs text-gray-500">Multi-Modal Wildlife Intelligence</p>
              </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 px-4 py-6 space-y-1">
              {navItems.map(({ path, icon: Icon, label }) => (
                <NavLink
                  key={path}
                  to={path}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200 ${
                      isActive
                        ? 'bg-green-500/10 text-green-400 border border-green-500/20 shadow-sm shadow-green-500/10'
                        : 'text-gray-400 hover:text-white hover:bg-gray-800/50'
                    }`
                  }
                >
                  <Icon className="w-5 h-5" />
                  {label}
                </NavLink>
              ))}
            </nav>

            {/* User Profile Footer */}
            <div className="px-4 py-4 border-t border-gray-800/50">
              <div className="flex items-center gap-3 p-3 rounded-xl bg-gray-800/40">
                <div className="w-9 h-9 rounded-full bg-gradient-to-br from-green-500 to-emerald-600 flex items-center justify-center text-white font-bold text-sm shadow-lg shadow-green-500/20">
                  JS
                </div>
                <div>
                  <p className="text-sm text-white font-medium">Jashkarn Singh</p>
                  <p className="text-[10px] text-gray-500">Admin</p>
                </div>
              </div>
            </div>
          </div>
        </aside>

        {/* Overlay */}
        {sidebarOpen && (
          <div className="fixed inset-0 bg-black/60 z-40 lg:hidden" onClick={() => setSidebarOpen(false)} />
        )}

        {/* Main Content */}
        <main className="flex-1 overflow-y-auto">
          {/* Top Bar */}
          <header className="sticky top-0 z-30 flex items-center justify-between px-6 py-4 bg-gray-950/80 backdrop-blur-xl border-b border-gray-800/50">
            <button
              className="lg:hidden p-2 rounded-lg hover:bg-gray-800"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-3">
              <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-500/10 border border-green-500/20">
                <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
                <span className="text-xs text-green-400 font-medium">AI Active</span>
              </div>
              <button
                onClick={() => setLaunched(false)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-800 border border-gray-700 text-gray-400 hover:text-white hover:border-gray-600 transition-all text-xs font-medium"
              >
                <Home className="w-3.5 h-3.5" />
                Home
              </button>
            </div>
          </header>

          {/* Page Content */}
          <div className="p-6">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/detect" element={<Detection />} />
              <Route path="/live" element={<LiveMonitor />} />
              <Route path="/chat" element={<Chatbot />} />
              <Route path="/analytics" element={<Analytics />} />
              <Route path="/alerts" element={<Alerts />} />
              <Route path="/incidents" element={<IncidentLog />} />
            </Routes>
          </div>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
