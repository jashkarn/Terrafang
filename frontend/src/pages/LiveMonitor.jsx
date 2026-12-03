import React, { useState, useRef, useEffect } from 'react'
import { 
  Camera, Play, Square, Settings, Maximize2, Minimize2, 
  AlertTriangle, Wifi, WifiOff, Plus, X, Radio, Eye
} from 'lucide-react'
import axios from 'axios'

const DEFAULT_CAMERAS = [
  { id: 1, name: 'Camera 1 - North Gate', url: '', active: false },
  { id: 2, name: 'Camera 2 - East Boundary', url: '', active: false },
  { id: 3, name: 'Camera 3 - South Field', url: '', active: false },
  { id: 4, name: 'Camera 4 - West Forest Edge', url: '', active: false },
]

function CameraFeed({ camera, onStart, onStop, onConfigure, expanded, onToggleExpand }) {
  const [frame, setFrame] = useState(null)
  const [detections, setDetections] = useState([])
  const [status, setStatus] = useState('disconnected') // disconnected, connecting, live
  const [stats, setStats] = useState({ fps: 0, detections: 0, uptime: '00:00' })
  const wsRef = useRef(null)
  const startTimeRef = useRef(null)
  const frameCountRef = useRef(0)

  useEffect(() => {
    if (camera.active && camera.url) {
      connectStream()
    }
    return () => disconnectStream()
  }, [camera.active, camera.url])

  // Update uptime
  useEffect(() => {
    if (status !== 'live') return
    const interval = setInterval(() => {
      if (startTimeRef.current) {
        const elapsed = Math.floor((Date.now() - startTimeRef.current) / 1000)
        const mins = Math.floor(elapsed / 60).toString().padStart(2, '0')
        const secs = (elapsed % 60).toString().padStart(2, '0')
        setStats(s => ({ ...s, uptime: `${mins}:${secs}` }))
      }
    }, 1000)
    return () => clearInterval(interval)
  }, [status])

  const connectStream = () => {
    setStatus('connecting')
    const wsUrl = `ws://${window.location.hostname}:8000/ws/camera/${camera.id}`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      setStatus('live')
      startTimeRef.current = Date.now()
      frameCountRef.current = 0
      // Send camera config
      ws.send(JSON.stringify({ action: 'start', url: camera.url }))
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      if (data.type === 'frame') {
        setFrame(`data:image/jpeg;base64,${data.image}`)
        frameCountRef.current++
        setStats(s => ({ ...s, fps: data.fps || Math.round(frameCountRef.current / ((Date.now() - startTimeRef.current) / 1000)) }))
      } else if (data.type === 'detection') {
        setDetections(data.detections || [])
        setStats(s => ({ ...s, detections: s.detections + (data.detections?.length || 0) }))
      } else if (data.type === 'error') {
        setStatus('disconnected')
      }
    }

    ws.onclose = () => {
      setStatus('disconnected')
    }

    ws.onerror = () => {
      setStatus('disconnected')
    }

    wsRef.current = ws
  }

  const disconnectStream = () => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
    setStatus('disconnected')
    setFrame(null)
    setDetections([])
  }

  const threatColor = (level) => {
    const colors = { critical: '#ef4444', high: '#f97316', medium: '#eab308', low: '#22c55e' }
    return colors[level] || '#6b7280'
  }

  return (
    <div className={`glass-card overflow-hidden flex flex-col ${expanded ? 'col-span-2 row-span-2' : ''}`}>
      {/* Camera Header */}
      <div className="flex items-center justify-between px-3 py-2 bg-gray-800/60 border-b border-gray-700/50">
        <div className="flex items-center gap-2 min-w-0">
          <div className={`w-2 h-2 rounded-full ${
            status === 'live' ? 'bg-green-500 animate-pulse' : 
            status === 'connecting' ? 'bg-yellow-500 animate-pulse' : 'bg-gray-600'
          }`} />
          <span className="text-xs font-medium text-white truncate">{camera.name}</span>
        </div>
        <div className="flex items-center gap-1">
          {status === 'live' && (
            <span className="text-[9px] px-1.5 py-0.5 rounded bg-red-500/20 text-red-400 font-medium flex items-center gap-1">
              <Radio className="w-2.5 h-2.5" />
              LIVE
            </span>
          )}
          <button onClick={onToggleExpand} className="p-1 rounded hover:bg-gray-700/50">
            {expanded ? <Minimize2 className="w-3 h-3 text-gray-400" /> : <Maximize2 className="w-3 h-3 text-gray-400" />}
          </button>
          <button onClick={() => onConfigure(camera)} className="p-1 rounded hover:bg-gray-700/50">
            <Settings className="w-3 h-3 text-gray-400" />
          </button>
        </div>
      </div>

      {/* Feed Area */}
      <div className="relative flex-1 min-h-[180px] bg-gray-900">
        {frame ? (
          <>
            <img src={frame} alt={camera.name} className="w-full h-full object-cover" />
            {/* Detection overlays */}
            {detections.length > 0 && (
              <div className="absolute top-2 left-2 flex flex-col gap-1">
                {detections.map((det, i) => (
                  <div key={i} className="flex items-center gap-1 px-2 py-0.5 rounded bg-black/70 backdrop-blur-sm">
                    <div className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: threatColor(det.threat_level) }} />
                    <span className="text-[10px] text-white font-medium capitalize">{det.species}</span>
                    <span className="text-[9px] text-gray-400">{(det.confidence * 100).toFixed(0)}%</span>
                  </div>
                ))}
              </div>
            )}
            {/* Alert flash for critical detections */}
            {detections.some(d => d.threat_level === 'critical') && (
              <div className="absolute inset-0 border-2 border-red-500 animate-pulse pointer-events-none rounded-b-xl" />
            )}
          </>
        ) : (
          <div className="flex flex-col items-center justify-center h-full text-gray-600">
            {status === 'connecting' ? (
              <>
                <div className="w-8 h-8 border-2 border-green-500/30 border-t-green-500 rounded-full animate-spin mb-2" />
                <p className="text-[10px]">Connecting...</p>
              </>
            ) : camera.url ? (
              <>
                <WifiOff className="w-8 h-8 mb-2 opacity-40" />
                <p className="text-[10px]">Disconnected</p>
              </>
            ) : (
              <>
                <Camera className="w-8 h-8 mb-2 opacity-30" />
                <p className="text-[10px]">No feed configured</p>
                <button 
                  onClick={() => onConfigure(camera)} 
                  className="mt-2 text-[10px] px-2 py-1 rounded bg-gray-800 text-gray-400 hover:text-white"
                >
                  Configure
                </button>
              </>
            )}
          </div>
        )}
      </div>

      {/* Status Bar */}
      <div className="flex items-center justify-between px-3 py-1.5 bg-gray-800/40 border-t border-gray-700/30 text-[9px] text-gray-500">
        <div className="flex items-center gap-3">
          <span>FPS: {stats.fps}</span>
          <span>Detections: {stats.detections}</span>
        </div>
        <span>{stats.uptime}</span>
      </div>
    </div>
  )
}

function LiveMonitor() {
  const [cameras, setCameras] = useState(() => {
    const saved = localStorage.getItem('wildlife_cameras')
    return saved ? JSON.parse(saved) : DEFAULT_CAMERAS
  })
  const [configuring, setConfiguring] = useState(null)
  const [configUrl, setConfigUrl] = useState('')
  const [configName, setConfigName] = useState('')
  const [expandedCamera, setExpandedCamera] = useState(null)
  const [globalDetections, setGlobalDetections] = useState([])

  // Save camera config to localStorage
  useEffect(() => {
    localStorage.setItem('wildlife_cameras', JSON.stringify(cameras))
  }, [cameras])

  const openConfig = (camera) => {
    setConfiguring(camera.id)
    setConfigUrl(camera.url)
    setConfigName(camera.name)
  }

  const saveConfig = () => {
    setCameras(cams => cams.map(c =>
      c.id === configuring
        ? { ...c, name: configName || c.name, url: configUrl, active: !!configUrl }
        : c
    ))
    setConfiguring(null)
  }

  const toggleCamera = (id) => {
    setCameras(cams => cams.map(c =>
      c.id === id ? { ...c, active: !c.active } : c
    ))
  }

  const activeCameras = cameras.filter(c => c.active).length

  return (
    <div className="space-y-4 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Camera className="w-7 h-7 text-green-500" />
            Live CCTV Monitor
          </h1>
          <p className="text-gray-500 text-sm mt-1">Real-time wildlife detection across 4 camera feeds</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-800 border border-gray-700 text-xs">
            <Wifi className={`w-3.5 h-3.5 ${activeCameras > 0 ? 'text-green-500' : 'text-gray-500'}`} />
            <span className="text-gray-300">{activeCameras}/4 Active</span>
          </div>
        </div>
      </div>

      {/* Info Banner */}
      <div className="glass-card p-4 border border-blue-500/20 bg-blue-500/5">
        <div className="flex items-start gap-3">
          <Eye className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-gray-300">
            <p className="font-medium text-white mb-1">Connect Your Camera Feeds</p>
            <p className="text-xs text-gray-400">
              Enter RTSP URLs (e.g., <code className="px-1 py-0.5 bg-gray-800 rounded text-green-400">rtsp://192.168.1.100:554/stream</code>), 
              HTTP streams (e.g., <code className="px-1 py-0.5 bg-gray-800 rounded text-green-400">http://camera-ip/video</code>), 
              or use <code className="px-1 py-0.5 bg-gray-800 rounded text-green-400">0</code> for your laptop webcam. 
              Each feed is processed through YOLOv8 for real-time wildlife detection.
            </p>
          </div>
        </div>
      </div>

      {/* Camera Grid */}
      <div className={`grid gap-3 ${expandedCamera ? 'grid-cols-2 grid-rows-2' : 'grid-cols-1 sm:grid-cols-2'}`} style={{ minHeight: '500px' }}>
        {cameras.map((camera) => (
          <CameraFeed
            key={camera.id}
            camera={camera}
            expanded={expandedCamera === camera.id}
            onToggleExpand={() => setExpandedCamera(expandedCamera === camera.id ? null : camera.id)}
            onStart={() => toggleCamera(camera.id)}
            onStop={() => toggleCamera(camera.id)}
            onConfigure={openConfig}
          />
        ))}
      </div>

      {/* Global Detection Log */}
      <div className="glass-card p-5">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-yellow-500" />
          Recent Detections Across All Cameras
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-gray-500 border-b border-gray-800">
                <th className="pb-2 text-left font-medium">Camera</th>
                <th className="pb-2 text-left font-medium">Species</th>
                <th className="pb-2 text-left font-medium">Threat</th>
                <th className="pb-2 text-left font-medium">Confidence</th>
                <th className="pb-2 text-left font-medium">Time</th>
              </tr>
            </thead>
            <tbody className="text-gray-400">
              {globalDetections.length > 0 ? (
                globalDetections.slice(0, 10).map((det, i) => (
                  <tr key={i} className="border-b border-gray-800/50">
                    <td className="py-2">{det.camera}</td>
                    <td className="py-2 capitalize text-white">{det.species}</td>
                    <td className="py-2">
                      <span className={`px-1.5 py-0.5 rounded text-[9px] font-medium ${
                        det.threat_level === 'critical' ? 'bg-red-500/10 text-red-400' :
                        det.threat_level === 'high' ? 'bg-orange-500/10 text-orange-400' :
                        'bg-yellow-500/10 text-yellow-400'
                      }`}>
                        {det.threat_level}
                      </span>
                    </td>
                    <td className="py-2">{(det.confidence * 100).toFixed(0)}%</td>
                    <td className="py-2">{det.time}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="5" className="py-6 text-center text-gray-600">
                    No detections yet. Start camera feeds to begin monitoring.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Camera Configuration Modal */}
      {configuring && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div className="glass-card p-6 w-full max-w-md">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-white">Configure Camera</h3>
              <button onClick={() => setConfiguring(null)} className="p-1 rounded hover:bg-gray-800">
                <X className="w-5 h-5 text-gray-400" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="text-xs text-gray-400 block mb-1">Camera Name</label>
                <input
                  value={configName}
                  onChange={(e) => setConfigName(e.target.value)}
                  placeholder="e.g., North Gate Camera"
                  className="input-field"
                />
              </div>
              <div>
                <label className="text-xs text-gray-400 block mb-1">Stream URL</label>
                <input
                  value={configUrl}
                  onChange={(e) => setConfigUrl(e.target.value)}
                  placeholder="rtsp://ip:port/stream or 0 for webcam"
                  className="input-field"
                />
                <p className="text-[10px] text-gray-600 mt-1">
                  Examples: rtsp://192.168.1.100:554/stream1 | http://camera-ip/mjpeg | 0 (webcam)
                </p>
              </div>

              <div className="p-3 rounded-xl bg-gray-800/50 text-xs text-gray-400 space-y-1">
                <p className="text-white font-medium mb-1">Supported formats:</p>
                <p>• RTSP streams from IP cameras</p>
                <p>• HTTP/MJPEG streams</p>
                <p>• USB webcams (use "0", "1", etc.)</p>
                <p>• Video file paths for testing</p>
              </div>

              <div className="flex gap-3">
                <button onClick={saveConfig} className="btn-primary flex-1">
                  Save & Connect
                </button>
                <button onClick={() => setConfiguring(null)} className="btn-secondary">
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default LiveMonitor
