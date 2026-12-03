import React, { useState, useRef, useEffect, useCallback } from 'react'
import { 
  Upload, Play, Pause, Square, Video, AlertTriangle, 
  CheckCircle, Loader, X, Eye, Zap, FileVideo
} from 'lucide-react'
import axios from 'axios'

function Detection() {
  const [file, setFile] = useState(null)
  const [videoId, setVideoId] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [progress, setProgress] = useState(0)
  const [currentFrame, setCurrentFrame] = useState(null)
  const [detections, setDetections] = useState([])
  const [allDetections, setAllDetections] = useState([])
  const [speciesFound, setSpeciesFound] = useState([])
  const [videoInfo, setVideoInfo] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [dragActive, setDragActive] = useState(false)

  const wsRef = useRef(null)
  const fileInputRef = useRef(null)
  const videoPlayerRef = useRef(null)
  const [videoUrl, setVideoUrl] = useState(null)
  const [customSpecies, setCustomSpecies] = useState([])
  const [speciesInput, setSpeciesInput] = useState('')

  // WebSocket connection for real-time updates
  const connectWebSocket = useCallback((vid) => {
    return new Promise((resolve) => {
      // Connect WebSocket directly to backend to avoid proxy issues
      const backendHost = window.location.hostname + ':8000'
      const wsUrl = `ws://${backendHost}/ws/detection/${vid}`
      console.log('[WS] Connecting to:', wsUrl)
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        console.log('[WS] Connected for video:', vid)
        resolve(ws)
      }

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)

        if (data.type === 'frame_update') {
          if (data.frame_image) {
            setCurrentFrame(`data:image/jpeg;base64,${data.frame_image}`)
            // Sync audio to frame timestamp
            if (videoPlayerRef.current) {
              const frameTime = data.timestamp || 0
              // Only seek if audio is more than 1s out of sync
              if (Math.abs(videoPlayerRef.current.currentTime - frameTime) > 1) {
                videoPlayerRef.current.currentTime = frameTime
              }
              if (videoPlayerRef.current.paused) {
                videoPlayerRef.current.play().catch(() => {})
              }
            }
          }
          setDetections(data.detections || [])
          setSpeciesFound(data.species_found || [])
          setAllDetections(prev => [...prev, ...(data.detections || []).map(d => ({...d, timestamp: data.timestamp}))])
          
          // Auto-activate night mode toggle if backend detected dark video
          
          // Update progress (estimate)
          if (videoInfo?.total_frames) {
            setProgress((data.frame_number / videoInfo.total_frames) * 100)
          }
        } else if (data.type === 'processing_complete') {
          setProcessing(false)
          setProgress(100)
          setResult(data)
          // Add audio detections to the timeline
          if (data.audio_detections && data.audio_detections.length > 0) {
            setAllDetections(prev => [...prev, ...data.audio_detections.map(ad => ({
              ...ad,
              isAudio: true,
            }))])
          }
        } else if (data.type === 'error') {
          setProcessing(false)
          setError(data.message)
        }
      }

      ws.onclose = () => {
        console.log('[WS] Disconnected')
      }

      ws.onerror = () => {
        console.log('[WS] Error connecting')
        resolve(null)
      }

      wsRef.current = ws
    })
  }, [videoInfo])

  useEffect(() => {
    return () => {
      if (wsRef.current) wsRef.current.close()
    }
  }, [])

  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0])
    }
  }

  const handleFileSelect = (selectedFile) => {
    const validTypes = ['video/mp4', 'video/avi', 'video/quicktime', 'video/x-matroska', 'video/webm']
    if (!validTypes.includes(selectedFile.type) && !selectedFile.name.match(/\.(mp4|avi|mov|mkv|webm|flv)$/i)) {
      setError('Please upload a valid video file (MP4, AVI, MOV, MKV, WebM)')
      return
    }
    setFile(selectedFile)
    setVideoUrl(URL.createObjectURL(selectedFile))
    setError(null)
    setResult(null)
    setAllDetections([])
    setDetections([])
    setSpeciesFound([])
    setCurrentFrame(null)
  }

  const handleUpload = async () => {
    if (!file) return

    setUploading(true)
    setError(null)

    // Send custom species to CLIP if any
    if (customSpecies.length > 0) {
      try {
        await axios.post('/api/species/custom', { species: customSpecies })
      } catch (err) {
        // Non-critical — CLIP enhancement is optional
        console.log('CLIP species setup failed (optional):', err)
      }
    }

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await axios.post('/api/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      setVideoId(response.data.video_id)
      setVideoInfo(response.data.video_info)
      setUploading(false)
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed')
      setUploading(false)
    }
  }

  const startProcessing = async () => {
    if (!videoId) return

    setProcessing(true)
    setProgress(0)
    setAllDetections([])
    setResult(null)
    setCurrentFrame(null)
    setDetections([])
    setSpeciesFound([])

    // Connect WebSocket and wait for it to be ready
    const ws = await connectWebSocket(videoId)
    if (!ws) {
      setError('Failed to connect WebSocket for live updates')
      setProcessing(false)
      return
    }

    // Small extra buffer to ensure server registers the connection
    await new Promise(resolve => setTimeout(resolve, 300))

    try {
      await axios.post(`/api/process/${videoId}`, {
        frame_skip: 3,
        send_alerts: true,
      })
    } catch (err) {
      setError(err.response?.data?.detail || 'Processing failed')
      setProcessing(false)
    }
  }

  const stopProcessing = async () => {
    if (!videoId) return
    try {
      await axios.post(`/api/process/${videoId}/stop`)
    } catch (err) {
      // ignore errors
    }
    setProcessing(false)
    if (wsRef.current) wsRef.current.close()
    if (videoPlayerRef.current) videoPlayerRef.current.pause()
  }

  const resetAll = () => {
    setFile(null)
    setVideoId(null)
    setVideoInfo(null)
    setCurrentFrame(null)
    setDetections([])
    setAllDetections([])
    setSpeciesFound([])
    setResult(null)
    setError(null)
    setProgress(0)
    setProcessing(false)
    if (wsRef.current) wsRef.current.close()
    if (videoUrl) URL.revokeObjectURL(videoUrl)
    setVideoUrl(null)
  }

  const threatColor = (level) => {
    const colors = {
      critical: 'bg-red-500/20 text-red-400 border-red-500/30',
      high: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
      medium: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
      low: 'bg-green-500/20 text-green-400 border-green-500/30',
    }
    return colors[level] || 'bg-gray-500/20 text-gray-400'
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Eye className="w-7 h-7 text-green-500" />
            Detection
          </h1>
          <p className="text-gray-500 mt-1">Upload video — AI detects wildlife, fire, smoke, and audio threats</p>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="flex items-center gap-3 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400">
          <AlertTriangle className="w-5 h-5 flex-shrink-0" />
          <p className="text-sm">{error}</p>
          <button onClick={() => setError(null)} className="ml-auto">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Section */}
        <div className="lg:col-span-2 space-y-4">
          {!videoId ? (
            <div
              className={`glass-card p-8 border-2 border-dashed transition-all duration-200 ${
                dragActive ? 'border-green-500 bg-green-500/5' : 'border-gray-700 hover:border-gray-600'
              }`}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
            >
              <div className="flex flex-col items-center justify-center py-10">
                {file ? (
                  <>
                    <FileVideo className="w-16 h-16 text-green-500 mb-4" />
                    <p className="text-white font-medium text-lg">{file.name}</p>
                    <p className="text-gray-500 text-sm mt-1">
                      {(file.size / (1024 * 1024)).toFixed(2)} MB
                    </p>

                    {/* Custom Species Input */}
                    <div className="w-full max-w-md mt-5">
                      <p className="text-xs text-gray-400 mb-2 text-center">
                        🔍 Add species to detect (CLIP zero-shot — type ANY animal name)
                      </p>
                      <div className="flex gap-2">
                        <input
                          type="text"
                          value={speciesInput}
                          onChange={(e) => setSpeciesInput(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' && speciesInput.trim()) {
                              const name = speciesInput.trim().toLowerCase()
                              if (!customSpecies.includes(name)) {
                                setCustomSpecies([...customSpecies, name])
                              }
                              setSpeciesInput('')
                            }
                          }}
                          placeholder="e.g. snow leopard, wild boar..."
                          className="flex-1 px-3 py-2 rounded-lg bg-gray-800 border border-gray-700 text-white text-sm placeholder-gray-500 focus:outline-none focus:border-green-500"
                        />
                        <button
                          onClick={() => {
                            if (speciesInput.trim()) {
                              const name = speciesInput.trim().toLowerCase()
                              if (!customSpecies.includes(name)) {
                                setCustomSpecies([...customSpecies, name])
                              }
                              setSpeciesInput('')
                            }
                          }}
                          className="px-3 py-2 rounded-lg bg-green-500/20 border border-green-500/50 text-green-400 text-sm hover:bg-green-500/30"
                        >
                          Add
                        </button>
                      </div>
                      {customSpecies.length > 0 && (
                        <div className="flex flex-wrap gap-2 mt-2">
                          {customSpecies.map((s) => (
                            <span key={s} className="flex items-center gap-1 px-2 py-1 rounded-full bg-green-500/10 border border-green-500/30 text-green-400 text-xs">
                              {s}
                              <button onClick={() => setCustomSpecies(customSpecies.filter(x => x !== s))} className="hover:text-red-400">
                                <X className="w-3 h-3" />
                              </button>
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="flex gap-3 mt-6">
                      <button
                        onClick={handleUpload}
                        disabled={uploading}
                        className="btn-primary flex items-center gap-2"
                      >
                        {uploading ? (
                          <>
                            <Loader className="w-4 h-4 animate-spin" />
                            Uploading...
                          </>
                        ) : (
                          <>
                            <Upload className="w-4 h-4" />
                            Upload & Analyze
                          </>
                        )}
                      </button>
                      <button onClick={resetAll} className="btn-secondary">
                        Change File
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <Upload className="w-16 h-16 text-gray-600 mb-4" />
                    <p className="text-white font-medium text-lg">Drop video file here</p>
                    <p className="text-gray-500 text-sm mt-1">or click to browse</p>
                    <p className="text-gray-600 text-xs mt-3">
                      Supports: MP4, AVI, MOV, MKV, WebM (Max 500MB)
                    </p>
                    <button
                      onClick={() => fileInputRef.current?.click()}
                      className="btn-primary mt-6"
                    >
                      Select Video
                    </button>
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="video/*"
                      className="hidden"
                      onChange={(e) => e.target.files[0] && handleFileSelect(e.target.files[0])}
                    />
                  </>
                )}
              </div>
            </div>
          ) : (
            <>
              {/* Video Info & Controls */}
              <div className="glass-card p-5">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-white font-medium">{file?.name}</p>
                    <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
                      {videoInfo && (
                        <>
                          <span>{videoInfo.width}x{videoInfo.height}</span>
                          <span>{videoInfo.fps?.toFixed(1)} FPS</span>
                          <span>{videoInfo.duration_seconds?.toFixed(1)}s</span>
                          <span>{videoInfo.total_frames} frames</span>
                        </>
                      )}
                    </div>
                    {customSpecies.length > 0 && (
                      <div className="flex items-center gap-2 mt-2">
                        <span className="text-[10px] uppercase tracking-wider text-purple-400 font-semibold">Filter:</span>
                        {customSpecies.map((s) => (
                          <span key={s} className="px-2 py-0.5 rounded-full bg-purple-500/15 border border-purple-500/30 text-purple-300 text-[11px] capitalize">
                            {s}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="flex gap-2">
                    {!processing && !result && (
                      <button onClick={startProcessing} className="btn-primary flex items-center gap-2">
                        <Play className="w-4 h-4" />
                        Start Detection
                      </button>
                    )}
                    {processing && (
                      <button onClick={stopProcessing} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-red-500/20 border border-red-500/50 text-red-400 hover:bg-red-500/30 transition-all font-medium text-sm">
                        <Square className="w-4 h-4" />
                        Stop
                      </button>
                    )}
                    <button onClick={resetAll} className="btn-secondary">
                      New Video
                    </button>
                  </div>
                </div>

                {/* Progress Bar */}
                {(processing || progress > 0) && (
                  <div className="mt-4">
                    <div className="flex justify-between text-xs text-gray-400 mb-1">
                      <span>{processing ? 'Processing...' : 'Complete'}</span>
                      <span>{progress.toFixed(0)}%</span>
                    </div>
                    <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-green-500 to-emerald-400 rounded-full transition-all duration-300"
                        style={{ width: `${progress}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Live Detection View */}
              <div className="glass-card overflow-hidden">
                {currentFrame ? (
                  <div className="relative" style={{ minHeight: '360px' }}>
                    <img
                      src={currentFrame}
                      alt="Detection Frame"
                      className="w-full h-auto"
                    />
                    {processing && (
                      <div className="absolute top-3 left-3 flex items-center gap-2 px-3 py-1.5 rounded-full bg-red-500/80 text-white text-xs font-medium">
                        <div className="w-2 h-2 bg-white rounded-full animate-pulse" />
                        LIVE DETECTION
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="flex items-center justify-center h-64 bg-gray-800/50">
                    <div className="text-center text-gray-500">
                      <Video className="w-12 h-12 mx-auto mb-2 opacity-30" />
                      <p className="text-sm">
                        {processing ? 'Waiting for frames...' : 'Click "Start Detection" to begin'}
                      </p>
                    </div>
                  </div>
                )}
              </div>

              {/* Audio Player — hidden, plays original video sound synced to detection */}
              {videoUrl && (
                <audio
                  ref={videoPlayerRef}
                  src={videoUrl}
                  preload="auto"
                  className="hidden"
                />
              )}
            </>
          )}

          {/* Results Summary */}
          {result && (
            <div className="glass-card p-6 border border-green-500/20">
              <div className="flex items-center gap-3 mb-4">
                <CheckCircle className="w-6 h-6 text-green-500" />
                <h3 className="text-lg font-semibold text-white">Detection Complete</h3>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="p-3 rounded-xl bg-gray-800/50">
                  <p className="text-xs text-gray-500">Total Detections</p>
                  <p className="text-xl font-bold text-white">{result.total_detections}</p>
                </div>
                <div className="p-3 rounded-xl bg-gray-800/50">
                  <p className="text-xs text-gray-500">Species Found</p>
                  <p className="text-xl font-bold text-white">{result.unique_species?.length || 0}</p>
                </div>
                <div className="p-3 rounded-xl bg-gray-800/50">
                  <p className="text-xs text-gray-500">Max Threat</p>
                  <p className={`text-xl font-bold capitalize ${
                    result.max_threat_level === 'critical' ? 'text-red-400' :
                    result.max_threat_level === 'high' ? 'text-orange-400' :
                    result.max_threat_level === 'medium' ? 'text-yellow-400' : 'text-green-400'
                  }`}>
                    {result.max_threat_level}
                  </p>
                </div>
                <div className="p-3 rounded-xl bg-gray-800/50">
                  <p className="text-xs text-gray-500">Processing Time</p>
                  <p className="text-xl font-bold text-white">{result.processing_time_seconds?.toFixed(1)}s</p>
                </div>
              </div>
            </div>
          )}

          {/* Detection Heatmap Timeline */}
          {allDetections.length > 0 && videoInfo?.duration_seconds && (
            <div className="glass-card p-6">
              <h3 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-orange-400" />
                Detection Timeline
              </h3>

              {/* Per-species timeline rows */}
              <div className="relative space-y-2">
                {/* Time labels */}
                <div className="flex justify-between text-[10px] text-gray-500 mb-2 pl-24">
                  <span>0:00</span>
                  <span>{Math.floor(videoInfo.duration_seconds / 2 / 60)}:{String(Math.floor(videoInfo.duration_seconds / 2 % 60)).padStart(2, '0')}</span>
                  <span>{Math.floor(videoInfo.duration_seconds / 60)}:{String(Math.floor(videoInfo.duration_seconds % 60)).padStart(2, '0')}</span>
                </div>

                {/* Species rows */}
                {(() => {
                  // Group detections by species
                  const speciesMap = {}
                  allDetections.forEach(det => {
                    if (!speciesMap[det.species]) {
                      speciesMap[det.species] = { threat_level: det.threat_level, timestamps: [], isAudio: det.isAudio, count: 0 }
                    }
                    speciesMap[det.species].timestamps.push(det.timestamp || 0)
                    speciesMap[det.species].count++
                  })

                  return Object.entries(speciesMap)
                    .sort((a, b) => {
                      const order = { critical: 0, high: 1, medium: 2, low: 3 }
                      return (order[a[1].threat_level] || 3) - (order[b[1].threat_level] || 3)
                    })
                    .slice(0, 8)
                    .map(([species, info]) => {
                      const color = info.threat_level === 'critical' ? 'bg-red-500' :
                                    info.threat_level === 'high' ? 'bg-orange-500' :
                                    info.threat_level === 'medium' ? 'bg-yellow-500' : 'bg-green-500'
                      const minTime = Math.min(...info.timestamps)
                      const maxTime = Math.max(...info.timestamps)
                      const startPct = (minTime / videoInfo.duration_seconds) * 100
                      const endPct = (maxTime / videoInfo.duration_seconds) * 100
                      const widthPct = Math.max(2, endPct - startPct)

                      return (
                        <div key={species} className="flex items-center gap-2">
                          <span className="text-[11px] text-gray-400 w-24 truncate capitalize text-right">{species}</span>
                          <div className="flex-1 h-5 bg-gray-800/60 rounded relative border border-gray-700/50">
                            <div
                              className={`absolute top-0.5 bottom-0.5 ${color} rounded opacity-80`}
                              style={{ left: `${startPct}%`, width: `${widthPct}%` }}
                              title={`${species}: ${info.count} detections from ${Math.floor(minTime/60)}:${String(Math.floor(minTime%60)).padStart(2,'0')} to ${Math.floor(maxTime/60)}:${String(Math.floor(maxTime%60)).padStart(2,'0')}`}
                            />
                            {/* Marker dots at first and last detection */}
                            <div className={`absolute top-1/2 -translate-y-1/2 w-2.5 h-2.5 rounded-full ${color} border-2 border-gray-900 z-10 ${info.isAudio ? 'rotate-45' : ''}`} style={{ left: `${startPct}%` }} />
                            {widthPct > 5 && (
                              <div className={`absolute top-1/2 -translate-y-1/2 w-2.5 h-2.5 rounded-full ${color} border-2 border-gray-900 z-10`} style={{ left: `${Math.min(98, startPct + widthPct)}%` }} />
                            )}
                          </div>
                          <span className="text-[10px] text-gray-500 w-10 text-right">{info.count}x</span>
                        </div>
                      )
                    })
                })()}

                {/* Legend */}
                <div className="flex items-center gap-4 mt-3 pt-3 border-t border-gray-800 text-[10px]">
                  <div className="flex items-center gap-1">
                    <div className="w-2.5 h-2.5 rounded-full bg-red-500" />
                    <span className="text-gray-400">Critical</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <div className="w-2.5 h-2.5 rounded-full bg-orange-500" />
                    <span className="text-gray-400">High</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <div className="w-2.5 h-2.5 rounded-full bg-yellow-500" />
                    <span className="text-gray-400">Medium</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <div className="w-2.5 h-2.5 rounded-full bg-green-500" />
                    <span className="text-gray-400">Low</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <div className="w-2.5 h-2.5 bg-purple-500 rotate-45" />
                    <span className="text-gray-400">Audio</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar - Live Detections */}
        <div className="space-y-4 lg:sticky lg:top-4 lg:self-start lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto">
          {/* Current Detections */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Zap className="w-4 h-4 text-yellow-500" />
              Live Detections
            </h3>
            {detections.length > 0 ? (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {detections.map((det, i) => (
                  <div key={i} className={`p-3 rounded-lg border ${threatColor(det.threat_level)}`}>
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium capitalize">{det.species}</span>
                      <span className="text-xs font-bold">{(det.confidence * 100).toFixed(0)}%</span>
                    </div>
                    <span className="text-[10px] uppercase tracking-wider opacity-70">{det.threat_level}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-gray-500 text-center py-4">
                {processing ? 'Scanning for wildlife...' : 'No active detections'}
              </p>
            )}
          </div>

          {/* Species Found */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Species Found</h3>
            {speciesFound.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {speciesFound.map((species) => (
                  <span key={species} className="px-3 py-1 rounded-full bg-green-500/10 text-green-400 text-xs border border-green-500/20 capitalize">
                    {species}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-gray-500 text-center py-4">None detected yet</p>
            )}
          </div>

          {/* Detection Stats */}
          <div className="glass-card p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Session Stats</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">Total Detections</span>
                <span className="text-white font-medium">{allDetections.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Unique Species</span>
                <span className="text-white font-medium">{speciesFound.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Status</span>
                <span className={`font-medium ${processing ? 'text-yellow-400' : result ? 'text-green-400' : 'text-gray-400'}`}>
                  {processing ? 'Processing' : result ? 'Complete' : 'Ready'}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Detection
