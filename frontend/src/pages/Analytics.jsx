import React, { useState, useEffect } from 'react'
import { BarChart3, PieChart, TrendingUp, Activity, RefreshCw, Shield, Flame, Headphones, Eye } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart as RechartPie, Pie, Cell, Area, AreaChart, RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis } from 'recharts'
import axios from 'axios'

const THREAT_COLORS = { critical: '#ef4444', high: '#f97316', medium: '#eab308', low: '#22c55e' }
const COLORS = ['#ef4444', '#f97316', '#eab308', '#22c55e', '#3b82f6', '#8b5cf6', '#ec4899', '#06b6d4']

function Analytics() {
  const [analytics, setAnalytics] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => { loadAnalytics() }, [])

  const loadAnalytics = async () => {
    setLoading(true)
    try {
      const response = await axios.get('/api/analytics')
      setAnalytics(response.data)
    } catch (err) {
      console.error('Failed to load analytics:', err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-green-500/30 border-t-green-500 rounded-full animate-spin" />
          <p className="text-gray-400 text-sm">Loading analytics...</p>
        </div>
      </div>
    )
  }

  const threatData = analytics?.threat_distribution?.map(item => ({
    name: item.threat_level,
    value: item.count,
    fill: THREAT_COLORS[item.threat_level] || '#6b7280',
  })) || []

  const speciesData = (analytics?.species_distribution || []).slice(0, 10).map(item => ({
    name: item.species,
    detections: item.count,
  }))

  const dailyData = analytics?.daily_activity?.map(item => ({
    date: item.date.split('-').slice(1).join('/'),
    count: item.count,
  })) || []

  // Categorize species into detection types
  const fireSmoke = (analytics?.species_distribution || []).filter(s => ['fire', 'smoke', 'fire_audio', 'fire_crackling'].includes(s.species))
  const audioThreats = (analytics?.species_distribution || []).filter(s => ['gunshot', 'vehicle_audio', 'chainsaw', 'human_speech', 'dog_bark', 'explosion'].includes(s.species))
  const wildlife = (analytics?.species_distribution || []).filter(s => !['fire', 'smoke', 'fire_audio', 'fire_crackling', 'gunshot', 'vehicle_audio', 'chainsaw', 'human_speech', 'dog_bark', 'explosion', 'poacher', 'vehicle'].includes(s.species))
  const intrusion = (analytics?.species_distribution || []).filter(s => ['poacher', 'vehicle', 'person'].includes(s.species))

  const sourceData = [
    { name: 'Wildlife', count: wildlife.reduce((sum, s) => sum + s.count, 0), color: '#22c55e' },
    { name: 'Intrusion', count: intrusion.reduce((sum, s) => sum + s.count, 0), color: '#ef4444' },
    { name: 'Fire/Smoke', count: fireSmoke.reduce((sum, s) => sum + s.count, 0), color: '#f97316' },
    { name: 'Audio', count: audioThreats.reduce((sum, s) => sum + s.count, 0), color: '#8b5cf6' },
  ].filter(d => d.count > 0)

  const totalDetections = analytics?.total_incidents || 0

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-600 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <BarChart3 className="w-5 h-5 text-white" />
            </div>
            Analytics
          </h1>
          <p className="text-gray-500 mt-1 text-sm">Detection patterns, threat distribution, and multi-modal AI insights</p>
        </div>
        <button onClick={loadAnalytics} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw className="w-4 h-4" />
          Refresh
        </button>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <Eye className="w-4 h-4 text-blue-400" />
            <p className="text-[10px] text-gray-500 uppercase tracking-wider">Total Detections</p>
          </div>
          <p className="text-2xl font-bold text-white">{totalDetections.toLocaleString()}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <Activity className="w-4 h-4 text-green-400" />
            <p className="text-[10px] text-gray-500 uppercase tracking-wider">Videos</p>
          </div>
          <p className="text-2xl font-bold text-white">{analytics?.total_videos_processed || 0}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <Shield className="w-4 h-4 text-red-400" />
            <p className="text-[10px] text-gray-500 uppercase tracking-wider">Alerts Sent</p>
          </div>
          <p className="text-2xl font-bold text-white">{analytics?.total_alerts_sent || 0}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <Flame className="w-4 h-4 text-orange-400" />
            <p className="text-[10px] text-gray-500 uppercase tracking-wider">Fire Events</p>
          </div>
          <p className="text-2xl font-bold text-orange-400">{fireSmoke.reduce((sum, s) => sum + s.count, 0)}</p>
        </div>
        <div className="glass-card p-4">
          <div className="flex items-center gap-2 mb-2">
            <Headphones className="w-4 h-4 text-purple-400" />
            <p className="text-[10px] text-gray-500 uppercase tracking-wider">Audio Threats</p>
          </div>
          <p className="text-2xl font-bold text-purple-400">{audioThreats.reduce((sum, s) => sum + s.count, 0)}</p>
        </div>
      </div>

      {/* Row 1: Species + Threat Pie + Source */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Species Bar Chart */}
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <Activity className="w-4 h-4 text-green-500" />
            Top Species Detected
          </h3>
          {speciesData.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={speciesData} layout="vertical" margin={{ top: 0, right: 20, left: 60, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" horizontal={false} />
                <XAxis type="number" stroke="#9ca3af" fontSize={10} />
                <YAxis type="category" dataKey="name" stroke="#9ca3af" fontSize={11} width={55} />
                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }} />
                <Bar dataKey="detections" radius={[0, 6, 6, 0]} animationBegin={200} animationDuration={1200} animationEasing="ease-out">
                  {speciesData.map((entry, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-500 text-sm">No data yet</div>
          )}
        </div>

        {/* Detection Source Breakdown */}
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <PieChart className="w-4 h-4 text-blue-500" />
            Detection Sources
          </h3>
          {sourceData.length > 0 ? (
            <>
              <ResponsiveContainer width="100%" height={180}>
                <RechartPie>
                  <Pie data={sourceData} cx="50%" cy="50%" innerRadius={45} outerRadius={75} dataKey="count" paddingAngle={3} animationBegin={200} animationDuration={1200} animationEasing="ease-out">
                    {sourceData.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }} />
                </RechartPie>
              </ResponsiveContainer>
              <div className="space-y-2 mt-2">
                {sourceData.map((item) => (
                  <div key={item.name} className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                      <span className="text-gray-300">{item.name}</span>
                    </div>
                    <span className="text-white font-medium">{item.count.toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-500 text-sm">No data yet</div>
          )}
        </div>
      </div>

      {/* Row 2: Threat Distribution + Daily Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Threat Level Breakdown */}
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <Shield className="w-4 h-4 text-red-500" />
            Threat Level Breakdown
          </h3>
          {threatData.length > 0 ? (
            <div className="space-y-3">
              {threatData.sort((a, b) => b.value - a.value).map((item) => {
                const pct = totalDetections > 0 ? (item.value / totalDetections * 100).toFixed(0) : 0
                return (
                  <div key={item.name}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-gray-300 capitalize font-medium">{item.name}</span>
                      <span className="text-xs text-gray-400">{item.value.toLocaleString()} ({pct}%)</span>
                    </div>
                    <div className="h-3 bg-gray-800 rounded-full overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-700"
                        style={{ width: `${pct}%`, backgroundColor: item.fill }}
                      />
                    </div>
                  </div>
                )
              })}
            </div>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-500 text-sm">No data yet</div>
          )}
        </div>

        {/* Daily Activity */}
        <div className="glass-card p-6">
          <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-blue-500" />
            Daily Activity (Last 7 Days)
          </h3>
          {dailyData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={dailyData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
                <defs>
                  <linearGradient id="colorDet" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="date" stroke="#9ca3af" fontSize={10} />
                <YAxis stroke="#9ca3af" fontSize={10} />
                <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }} />
                <Area type="monotone" dataKey="count" stroke="#22c55e" strokeWidth={2} fillOpacity={1} fill="url(#colorDet)" animationBegin={300} animationDuration={1500} animationEasing="ease-out" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-gray-500 text-sm">No daily data yet</div>
          )}
        </div>
      </div>

      {/* Row 3: Top Threats Table */}
      <div className="glass-card p-6">
        <h3 className="text-sm font-semibold text-white mb-4">Top Detected Threats</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800">
                <th className="text-left text-[10px] text-gray-500 uppercase pb-3 font-medium">Species</th>
                <th className="text-left text-[10px] text-gray-500 uppercase pb-3 font-medium">Type</th>
                <th className="text-left text-[10px] text-gray-500 uppercase pb-3 font-medium">Detections</th>
                <th className="text-left text-[10px] text-gray-500 uppercase pb-3 font-medium">% of Total</th>
                <th className="text-left text-[10px] text-gray-500 uppercase pb-3 font-medium">Bar</th>
              </tr>
            </thead>
            <tbody>
              {(analytics?.species_distribution || []).slice(0, 8).map((item, i) => {
                const pct = totalDetections > 0 ? (item.count / totalDetections * 100) : 0
                const type = ['fire', 'smoke', 'fire_audio', 'fire_crackling'].includes(item.species) ? 'Fire/Smoke' :
                             ['gunshot', 'vehicle_audio', 'chainsaw'].includes(item.species) ? 'Audio' :
                             ['poacher', 'vehicle', 'person'].includes(item.species) ? 'Intrusion' : 'Wildlife'
                const typeColor = type === 'Fire/Smoke' ? 'text-orange-400 bg-orange-500/10' :
                                  type === 'Audio' ? 'text-purple-400 bg-purple-500/10' :
                                  type === 'Intrusion' ? 'text-red-400 bg-red-500/10' : 'text-green-400 bg-green-500/10'
                return (
                  <tr key={item.species} className="border-b border-gray-800/50">
                    <td className="py-2.5 text-white font-medium capitalize">{item.species}</td>
                    <td className="py-2.5">
                      <span className={`text-[10px] px-2 py-0.5 rounded-full ${typeColor}`}>{type}</span>
                    </td>
                    <td className="py-2.5 text-gray-300">{item.count.toLocaleString()}</td>
                    <td className="py-2.5 text-gray-400">{pct.toFixed(1)}%</td>
                    <td className="py-2.5 w-32">
                      <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                        <div className="h-full bg-green-500 rounded-full" style={{ width: `${Math.min(100, pct * 2)}%` }} />
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export default Analytics
