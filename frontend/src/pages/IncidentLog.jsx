import React, { useState, useEffect } from 'react'
import { History, Filter, Search, Eye, Download, ChevronLeft, ChevronRight } from 'lucide-react'
import axios from 'axios'

function IncidentLog() {
  const [incidents, setIncidents] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(0)
  const today = new Date().toISOString().split('T')[0]
  const [filters, setFilters] = useState({
    species: '',
    threat_level: '',
    date_from: today,
    date_to: today,
  })
  const [selectedImage, setSelectedImage] = useState(null)

  const limit = 20

  useEffect(() => {
    loadIncidents()
  }, [page, filters])

  const loadIncidents = async () => {
    setLoading(true)
    try {
      const params = {
        limit,
        offset: page * limit,
      }
      if (filters.species) params.species = filters.species
      if (filters.threat_level) params.threat_level = filters.threat_level
      if (filters.date_from) params.date_from = filters.date_from
      if (filters.date_to) params.date_to = filters.date_to

      const response = await axios.get('/api/incidents', { params })
      setIncidents(response.data.incidents || [])
      setTotal(response.data.total || 0)
    } catch (err) {
      console.error('Failed to load incidents:', err)
    } finally {
      setLoading(false)
    }
  }

  const threatBadge = (level) => {
    const styles = {
      critical: 'bg-red-500/10 text-red-400 border-red-500/30',
      high: 'bg-orange-500/10 text-orange-400 border-orange-500/30',
      medium: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30',
      low: 'bg-green-500/10 text-green-400 border-green-500/30',
    }
    return styles[level] || 'bg-gray-500/10 text-gray-400 border-gray-500/30'
  }

  const totalPages = Math.ceil(total / limit)

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <History className="w-7 h-7 text-green-500" />
          Incident Log
        </h1>
        <p className="text-gray-500 mt-1">Complete detection history — visual, audio, and fire/smoke events with timestamped evidence</p>
      </div>

      {/* Filters */}
      <div className="glass-card p-4">
        <div className="flex flex-wrap items-center gap-3">
          <Filter className="w-4 h-4 text-gray-500" />
          <select
            value={filters.species}
            onChange={(e) => { setFilters(f => ({ ...f, species: e.target.value })); setPage(0) }}
            className="input-field w-auto text-sm py-2"
          >
            <option value="">All Species</option>
            <optgroup label="Wildlife">
              <option value="bear">Bear</option>
              <option value="elephant">Elephant</option>
              <option value="tiger">Tiger</option>
              <option value="leopard">Leopard</option>
              <option value="wolf">Wolf</option>
              <option value="snake">Snake</option>
              <option value="crocodile">Crocodile</option>
              <option value="deer">Deer</option>
              <option value="monkey">Monkey</option>
            </optgroup>
            <optgroup label="Fire & Smoke">
              <option value="fire">Fire</option>
              <option value="smoke">Smoke</option>
              <option value="fire_audio">Fire (Audio)</option>
              <option value="fire_crackling">Fire Crackling</option>
            </optgroup>
            <optgroup label="Intrusion">
              <option value="poacher">Poacher/Person</option>
              <option value="vehicle">Vehicle</option>
              <option value="vehicle_audio">Vehicle (Audio)</option>
              <option value="gunshot">Gunshot (Audio)</option>
              <option value="chainsaw">Chainsaw (Audio)</option>
            </optgroup>
          </select>
          <select
            value={filters.threat_level}
            onChange={(e) => { setFilters(f => ({ ...f, threat_level: e.target.value })); setPage(0) }}
            className="input-field w-auto text-sm py-2"
          >
            <option value="">All Threats</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <input
            type="date"
            value={filters.date_from}
            onChange={(e) => { setFilters(f => ({ ...f, date_from: e.target.value })); setPage(0) }}
            className="input-field w-auto text-sm py-2 text-gray-300"
            title="From date"
          />
          <span className="text-gray-600 text-xs">to</span>
          <input
            type="date"
            value={filters.date_to}
            onChange={(e) => { setFilters(f => ({ ...f, date_to: e.target.value })); setPage(0) }}
            className="input-field w-auto text-sm py-2 text-gray-300"
            title="To date"
          />
          <span className="text-xs text-gray-500 ml-auto">
            {total} total incidents
          </span>
        </div>
      </div>

      {/* Incidents Table */}
      <div className="glass-card overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="w-10 h-10 border-4 border-green-500/30 border-t-green-500 rounded-full animate-spin" />
          </div>
        ) : incidents.length > 0 ? (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-gray-800/50 border-b border-gray-700/50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Species</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Threat</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Confidence</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Time in Video</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Detected At</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Alert</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Location</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Evidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-800/50">
                  {incidents.map((incident) => (
                    <tr key={incident.id} className="hover:bg-gray-800/30 transition-colors">
                      <td className="px-4 py-3">
                        <span className="text-white font-medium capitalize">{incident.species}</span>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`text-[10px] px-2 py-0.5 rounded-full border font-medium uppercase ${threatBadge(incident.threat_level)}`}>
                          {incident.threat_level}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <div className="w-16 h-1.5 bg-gray-700 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-green-500 rounded-full"
                              style={{ width: `${incident.confidence * 100}%` }}
                            />
                          </div>
                          <span className="text-gray-400 text-xs">{(incident.confidence * 100).toFixed(0)}%</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-gray-400">
                        {incident.timestamp_in_video?.toFixed(1)}s
                      </td>
                      <td className="px-4 py-3 text-gray-400 text-xs">
                        {incident.detected_at ? new Date(incident.detected_at).toLocaleString() : '-'}
                      </td>
                      <td className="px-4 py-3">
                        {incident.alert_sent ? (
                          <span className="text-green-400 text-xs">✓ Sent</span>
                        ) : (
                          <span className="text-gray-600 text-xs">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <a
                          href={`https://maps.google.com/?q=${incident.gps_latitude || '28.6139'},${incident.gps_longitude || '77.2090'}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-blue-400 hover:text-blue-300 text-xs flex items-center gap-1"
                        >
                          📍 {incident.gps_latitude || '28.6139'}, {incident.gps_longitude || '77.2090'}
                        </a>
                      </td>
                      <td className="px-4 py-3">
                        {incident.image_path ? (
                          <button
                            onClick={() => setSelectedImage(incident.image_path)}
                            className="flex items-center gap-1 text-blue-400 hover:text-blue-300 text-xs"
                          >
                            <Eye className="w-3 h-3" />
                            View
                          </button>
                        ) : (
                          <span className="text-gray-600 text-xs">—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="flex items-center justify-between px-4 py-3 border-t border-gray-800/50">
              <p className="text-xs text-gray-500">
                Showing {page * limit + 1}-{Math.min((page + 1) * limit, total)} of {total}
              </p>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setPage(p => Math.max(0, p - 1))}
                  disabled={page === 0}
                  className="p-2 rounded-lg hover:bg-gray-800 disabled:opacity-30 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <span className="text-xs text-gray-400">{page + 1} / {totalPages || 1}</span>
                <button
                  onClick={() => setPage(p => Math.min(totalPages - 1, p + 1))}
                  disabled={page >= totalPages - 1}
                  className="p-2 rounded-lg hover:bg-gray-800 disabled:opacity-30 disabled:cursor-not-allowed"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="flex flex-col items-center justify-center py-16 text-gray-500">
            <History className="w-12 h-12 mb-3 opacity-30" />
            <p className="text-sm">No incidents recorded yet</p>
            <p className="text-xs text-gray-600 mt-1">Process a video to see detections here</p>
          </div>
        )}
      </div>

      {/* Image Preview Modal */}
      {selectedImage && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4"
          onClick={() => setSelectedImage(null)}
        >
          <div className="glass-card p-2 max-w-2xl max-h-[80vh] overflow-hidden" onClick={e => e.stopPropagation()}>
            <img
              src={selectedImage}
              alt="Detection Evidence"
              className="w-full h-auto rounded-xl"
            />
            <div className="flex justify-end mt-2 px-2 pb-2">
              <button
                onClick={() => setSelectedImage(null)}
                className="btn-secondary text-sm"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default IncidentLog
