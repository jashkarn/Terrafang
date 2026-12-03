import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { 
  Shield, AlertTriangle, Eye, Video, TrendingUp, 
  Activity, ArrowRight, Zap, Flame, Headphones, Filter, Wifi
} from 'lucide-react'
import axios from 'axios'

function Dashboard() {
  const [analytics, setAnalytics] = useState(null)
  const [systemInfo, setSystemInfo] = useState(null)
  const [recentVideos, setRecentVideos] = useState([])
  const [loading, setLoading] = useState(true)
  const [countersReady, setCountersReady] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    if (!loading) {
      setTimeout(() => setCountersReady(true), 300)
    }
  }, [loading])

  const loadData = async () => {
    try {
      const [analyticsRes, systemRes, videosRes] = await Promise.all([
        axios.get('/api/analytics').catch(() => ({ data: null })),
        axios.get('/api/system-info').catch(() => ({ data: null })),
        axios.get('/api/videos').catch(() => ({ data: { sessions: [] } })),
      ])
      setAnalytics(analyticsRes.data)
      setSystemInfo(systemRes.data)
      setRecentVideos(videosRes.data.sessions?.slice(0, 5) || [])
    } catch (err) {
      console.error('Failed to load dashboard data:', err)
    } finally {
      setLoading(false)
    }
  }

  const stats = [
    { label: 'Total Detections', value: analytics?.total_incidents || 0, icon: Eye, color: 'from-blue-500 to-cyan-500', iconBg: 'bg-blue-500/10', iconColor: 'text-blue-400' },
    { label: 'Videos Processed', value: analytics?.total_videos_processed || 0, icon: Video, color: 'from-purple-500 to-pink-500', iconBg: 'bg-purple-500/10', iconColor: 'text-purple-400' },
    { label: 'Alerts Sent', value: analytics?.total_alerts_sent || 0, icon: AlertTriangle, color: 'from-orange-500 to-red-500', iconBg: 'bg-orange-500/10', iconColor: 'text-orange-400' },
    { label: 'Avg Confidence', value: `${((analytics?.average_confidence || 0) * 100).toFixed(0)}%`, icon: TrendingUp, color: 'from-green-500 to-emerald-500', iconBg: 'bg-green-500/10', iconColor: 'text-green-400' },
  ]

  const threatColor = (level) => ({
    critical: 'text-red-400 bg-red-500/10 border border-red-500/20',
    high: 'text-orange-400 bg-orange-500/10 border border-orange-500/20',
    medium: 'text-yellow-400 bg-yellow-500/10 border border-yellow-500/20',
    low: 'text-green-400 bg-green-500/10 border border-green-500/20',
    none: 'text-gray-400 bg-gray-500/10 border border-gray-500/20',
  }[level] || 'text-gray-400 bg-gray-500/10')

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="flex flex-col items-center gap-4">
          <div className="relative w-16 h-16">
            <div className="w-16 h-16 border-4 border-green-500/20 border-t-green-500 rounded-full animate-spin" />
            <div className="absolute inset-0 flex items-center justify-center">
              <Shield className="w-6 h-6 text-green-500/50" />
            </div>
          </div>
          <p className="text-gray-400 text-sm">Loading Terrafang...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 animate-fade-in">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-green-500 to-green-700 flex items-center justify-center shadow-lg shadow-green-500/20">
              <Shield className="w-5 h-5 text-white" />
            </div>
            Dashboard
          </h1>
          <p className="text-gray-500 mt-1 text-sm">Vision + Audio + Fire/Smoke + Predictive Fire Intelligence</p>
        </div>
        <Link to="/detect" className="btn-primary flex items-center gap-2 w-fit text-sm">
          <Zap className="w-4 h-4" />
          Start Detection
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map(({ label, value, icon: Icon, color, iconBg, iconColor }, i) => (
          <div key={label} className={`stat-card animate-slide-up stagger-${i + 1}`}>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[11px] text-gray-500 uppercase tracking-wider font-medium">{label}</p>
                <p className={`text-3xl font-black text-white mt-2 ${countersReady ? 'animate-count-up' : ''}`}>{value}</p>
              </div>
              <div className={`w-14 h-14 rounded-2xl ${iconBg} flex items-center justify-center border border-gray-700/50`}>
                <Icon className={`w-7 h-7 ${iconColor}`} />
              </div>
            </div>
            {/* Bottom accent line */}
            <div className={`absolute bottom-0 left-4 right-4 h-[2px] rounded-full bg-gradient-to-r ${color} opacity-40`} />
          </div>
        ))}
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Species Distribution */}
        <div className="glass-card p-6 lg:col-span-2 animate-slide-up stagger-3">
          <h3 className="text-base font-semibold text-white mb-5 flex items-center gap-2">
            <Activity className="w-5 h-5 text-green-500" />
            Species Distribution
          </h3>
          {analytics?.species_distribution?.length > 0 ? (
            <div className="space-y-3">
              {analytics.species_distribution.slice(0, 8).map((item, i) => {
                const maxCount = analytics.species_distribution[0]?.count || 1
                const pct = Math.min(100, (item.count / maxCount) * 100)
                return (
                  <div key={item.species} className="flex items-center gap-3 group">
                    <span className="text-xs text-gray-400 w-20 capitalize truncate group-hover:text-white transition-colors">{item.species}</span>
                    <div className="flex-1 h-7 bg-gray-800/80 rounded-lg overflow-hidden relative">
                      <div
                        className="h-full bg-gradient-to-r from-green-600 to-emerald-400 rounded-lg flex items-center px-3 animate-bar-grow"
                        style={{ width: `${pct}%`, animationDelay: `${i * 0.1}s` }}
                      >
                        <span className="text-[11px] text-white font-bold whitespace-nowrap">{item.count.toLocaleString()}</span>
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-40 text-gray-500">
              <Eye className="w-10 h-10 mb-2 opacity-30" />
              <p className="text-sm">No detections yet. Upload a video to begin.</p>
            </div>
          )}
        </div>

        {/* Recent Activity */}
        <div className="glass-card p-6 animate-slide-up stagger-4">
          <h3 className="text-base font-semibold text-white mb-5 flex items-center gap-2">
            <Video className="w-5 h-5 text-purple-400" />
            Recent Videos
          </h3>
          {recentVideos.length > 0 ? (
            <div className="space-y-2.5">
              {recentVideos.map((video, i) => (
                <div key={video.video_id} className={`p-3 rounded-xl bg-gray-800/40 border border-gray-700/40 hover:border-gray-600/60 transition-all duration-200 hover:bg-gray-800/60 animate-slide-up stagger-${i + 1}`}>
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-white font-medium truncate max-w-[150px]">
                      {video.filename}
                    </p>
                    <span className={`text-[9px] px-2 py-0.5 rounded-full font-bold uppercase ${threatColor(video.max_threat_level)}`}>
                      {video.max_threat_level}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 mt-1.5 text-[11px] text-gray-500">
                    <span>{video.total_detections} detections</span>
                    <span className="w-1 h-1 rounded-full bg-gray-600" />
                    <span className={video.status === 'completed' ? 'text-green-500' : 'text-yellow-500'}>{video.status}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-40 text-gray-500">
              <Video className="w-10 h-10 mb-2 opacity-30" />
              <p className="text-sm">No videos processed yet</p>
            </div>
          )}
        </div>
      </div>

      {/* System Status */}
      <div className="glass-card p-6 animate-slide-up stagger-5">
        <h3 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
          <Wifi className="w-5 h-5 text-green-500" />
          System Status
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {[
            { active: true, title: 'YOLOv8x + Fire/Smoke YOLOv11', desc: `${systemInfo?.detection_mode || 'Active'} · ${((systemInfo?.confidence_threshold || 0.40) * 100).toFixed(0)}% conf`, icon: Eye },
            { active: systemInfo?.alerts_enabled, title: 'Email Alerts', desc: systemInfo?.alerts_enabled ? 'Gmail SMTP Active' : 'Simulation Mode', icon: AlertTriangle },
            { active: true, title: 'Audio AI (PANNs)', desc: '527 classes · Gunshot, Fire, Vehicle', icon: Headphones },
            { active: true, title: 'CLIP Species Filter', desc: 'Zero-shot detection', icon: Filter },
            { active: true, title: 'Incident Logging', desc: 'SQLite DB · Visual + Audio + Fire', icon: Activity },
            { active: systemInfo?.chatbot_ai_enabled, title: 'Safety Chatbot', desc: systemInfo?.chatbot_ai_enabled ? 'Gemini AI' : 'Local Knowledge', icon: Shield },
          ].map(({ active, title, desc, icon: Icon }) => (
            <div key={title} className="flex items-center gap-3 p-3 rounded-xl bg-gray-800/30 border border-gray-800/50 hover:border-gray-700/80 transition-all">
              <div className="relative">
                <div className={`w-2.5 h-2.5 rounded-full ${active ? 'bg-green-500' : 'bg-yellow-500'}`} />
                {active && <div className="absolute inset-0 w-2.5 h-2.5 rounded-full bg-green-500 animate-ping opacity-30" />}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs text-white font-medium flex items-center gap-1.5 truncate">
                  <Icon className="w-3 h-3 text-gray-400 flex-shrink-0" />
                  {title}
                </p>
                <p className="text-[10px] text-gray-500 mt-0.5 truncate">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export default Dashboard
