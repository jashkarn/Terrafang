import React, { useState, useEffect } from 'react'
import { Bell, Send, CheckCircle, XCircle, Clock, AlertTriangle, TestTube, Eye, EyeOff } from 'lucide-react'
import axios from 'axios'

function Alerts() {
  const [alerts, setAlerts] = useState([])
  const [alertsEnabled, setAlertsEnabled] = useState(false)
  const [emailSender, setEmailSender] = useState('')
  const [emailRecipients, setEmailRecipients] = useState('')
  const [showEmails, setShowEmails] = useState(false)
  const [loading, setLoading] = useState(true)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState(null)
  const [alertPage, setAlertPage] = useState(0)
  const [alertDateFrom, setAlertDateFrom] = useState(new Date().toISOString().split('T')[0])
  const [alertDateTo, setAlertDateTo] = useState(new Date().toISOString().split('T')[0])
  const alertsPerPage = 10

  useEffect(() => {
    loadAlerts()
  }, [])

  const loadAlerts = async () => {
    try {
      const response = await axios.get('/api/alerts/history')
      setAlerts(response.data.alerts || [])
      setAlertsEnabled(response.data.alerts_enabled)
      setEmailSender(response.data.email_sender || '')
      setEmailRecipients(response.data.email_recipients || '')
    } catch (err) {
      console.error('Failed to load alerts:', err)
    } finally {
      setLoading(false)
    }
  }

  const sendTestAlert = async () => {
    setTesting(true)
    setTestResult(null)
    try {
      const response = await axios.post('/api/alerts/test')
      setTestResult(response.data)
      // Reload alerts after test
      setTimeout(loadAlerts, 1000)
    } catch (err) {
      setTestResult({ status: 'error', message: 'Test alert failed' })
    } finally {
      setTesting(false)
    }
  }

  const threatColor = (level) => {
    const colors = {
      critical: 'text-red-400 bg-red-500/10 border-red-500/30',
      high: 'text-orange-400 bg-orange-500/10 border-orange-500/30',
      medium: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/30',
      low: 'text-green-400 bg-green-500/10 border-green-500/30',
    }
    return colors[level] || 'text-gray-400 bg-gray-500/10 border-gray-500/30'
  }

  const statusIcon = (status) => {
    switch (status) {
      case 'sent': return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'failed': return <XCircle className="w-4 h-4 text-red-500" />
      case 'simulated': return <Clock className="w-4 h-4 text-yellow-500" />
      default: return <Clock className="w-4 h-4 text-gray-500" />
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-12 h-12 border-4 border-green-500/30 border-t-green-500 rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Bell className="w-7 h-7 text-green-500" />
            Alert Management
          </h1>
          <p className="text-gray-500 mt-1">Email notifications with fire spread predictions for wildlife detections</p>
        </div>
        <button
          onClick={sendTestAlert}
          disabled={testing}
          className="btn-secondary flex items-center gap-2 text-sm"
        >
          {testing ? (
            <>
              <div className="w-4 h-4 border-2 border-gray-400/30 border-t-gray-400 rounded-full animate-spin" />
              Sending...
            </>
          ) : (
            <>
              <TestTube className="w-4 h-4" />
              Send Test Alert
            </>
          )}
        </button>
      </div>

      {/* Status Card */}
      <div className="glass-card p-6">
        <div className="flex items-center gap-4">
          <div className={`w-4 h-4 rounded-full ${alertsEnabled ? 'bg-green-500' : 'bg-yellow-500'} animate-pulse`} />
          <div>
            <p className="text-white font-medium">
              {alertsEnabled ? 'Email Alerts Active (Gmail SMTP)' : 'Alert System in Simulation Mode'}
            </p>
            <p className="text-xs text-gray-500 mt-0.5">
              {alertsEnabled
                ? 'Alerts sent via email with detection images and fire spread predictions attached'
                : 'Configure EMAIL credentials in .env to enable real alerts. Currently logging alerts locally.'}
            </p>
            {alertsEnabled && emailSender && (
              <div className="mt-3 p-3 rounded-lg bg-gray-800/50 border border-gray-700/50">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[10px] text-gray-500 uppercase tracking-wider font-medium">Email Details</span>
                  <button
                    onClick={() => setShowEmails(!showEmails)}
                    className="p-1 rounded-md hover:bg-gray-700/50 text-gray-500 hover:text-white transition-colors"
                    title={showEmails ? 'Hide emails' : 'Show emails'}
                  >
                    {showEmails ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  </button>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-gray-500">From:</span>
                  <span className="text-green-400 font-medium font-mono">
                    {showEmails ? emailSender : emailSender.replace(/(.{3}).*(@.*)/, '$1•••••$2')}
                  </span>
                </div>
                <div className="flex items-center gap-2 text-xs mt-1.5">
                  <span className="text-gray-500">To:</span>
                  <span className="text-blue-400 font-medium font-mono">
                    {showEmails ? emailRecipients : emailRecipients.replace(/(.{3}).*(@.*)/, '$1•••••$2')}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Test Result */}
      {testResult && (
        <div className={`glass-card p-4 border ${testResult.status === 'sent' ? 'border-green-500/30' : 'border-yellow-500/30'}`}>
          <div className="flex items-center gap-3">
            {testResult.status === 'sent' ? (
              <CheckCircle className="w-5 h-5 text-green-500" />
            ) : (
              <AlertTriangle className="w-5 h-5 text-yellow-500" />
            )}
            <div>
              <p className="text-sm text-white font-medium">{testResult.message}</p>
              {testResult.simulated && (
                <p className="text-xs text-gray-500 mt-0.5">Alert was simulated (no actual message sent)</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Alert History */}
      <div className="glass-card p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-white">Alert History</h3>
          <div className="flex items-center gap-2">
            <input
              type="date"
              value={alertDateFrom}
              onChange={(e) => { setAlertDateFrom(e.target.value); setAlertPage(0) }}
              className="input-field w-auto text-xs py-1.5 px-3 text-gray-300"
            />
            <span className="text-gray-600 text-xs">to</span>
            <input
              type="date"
              value={alertDateTo}
              onChange={(e) => { setAlertDateTo(e.target.value); setAlertPage(0) }}
              className="input-field w-auto text-xs py-1.5 px-3 text-gray-300"
            />
          </div>
        </div>
        
        {(() => {
          const filtered = alerts.filter(a => {
            const alertDate = new Date(a.sent_at).toISOString().split('T')[0]
            if (alertDateFrom && alertDate < alertDateFrom) return false
            if (alertDateTo && alertDate > alertDateTo) return false
            return true
          })
          const totalPages = Math.ceil(filtered.length / alertsPerPage)
          const paginated = filtered.slice(alertPage * alertsPerPage, (alertPage + 1) * alertsPerPage)

          return filtered.length > 0 ? (
            <>
              <div className="space-y-3">
                {paginated.map((alert) => (
                  <div key={alert.id} className="flex items-center gap-4 p-4 rounded-xl bg-gray-800/40 border border-gray-700/50">
                    {statusIcon(alert.status)}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="text-sm text-white font-medium capitalize">{alert.species}</p>
                        <span className={`text-[10px] px-2 py-0.5 rounded-full border font-medium ${threatColor(alert.threat_level)}`}>
                          {alert.threat_level}
                        </span>
                      </div>
                      <div className="flex items-center gap-3 mt-1 text-xs text-gray-500">
                        <span className="flex items-center gap-1">
                          <Send className="w-3 h-3" />
                          {alert.channel}
                        </span>
                        <span>{alert.recipients?.split(',').length || 0} recipients</span>
                        <span>{new Date(alert.sent_at).toLocaleString()}</span>
                      </div>
                    </div>
                    <span className={`text-xs px-2 py-1 rounded-full ${
                      alert.status === 'sent' ? 'bg-green-500/10 text-green-400' :
                      alert.status === 'simulated' ? 'bg-yellow-500/10 text-yellow-400' :
                      'bg-red-500/10 text-red-400'
                    }`}>
                      {alert.status}
                    </span>
                  </div>
                ))}
              </div>
              {/* Pagination */}
              {totalPages > 1 && (
                <div className="flex items-center justify-between mt-4 pt-4 border-t border-gray-800/50">
                  <p className="text-xs text-gray-500">
                    Showing {alertPage * alertsPerPage + 1}-{Math.min((alertPage + 1) * alertsPerPage, filtered.length)} of {filtered.length}
                  </p>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setAlertPage(p => Math.max(0, p - 1))}
                      disabled={alertPage === 0}
                      className="px-3 py-1 rounded-lg text-xs bg-gray-800 text-gray-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed"
                    >
                      Prev
                    </button>
                    <span className="text-xs text-gray-400">{alertPage + 1} / {totalPages}</span>
                    <button
                      onClick={() => setAlertPage(p => Math.min(totalPages - 1, p + 1))}
                      disabled={alertPage >= totalPages - 1}
                      className="px-3 py-1 rounded-lg text-xs bg-gray-800 text-gray-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="flex flex-col items-center justify-center py-12 text-gray-500">
              <Bell className="w-12 h-12 mb-3 opacity-30" />
              <p className="text-sm">No alerts for this date</p>
              <p className="text-xs text-gray-600 mt-1">Try selecting a different date</p>
            </div>
          )
        })()}
      </div>

      {/* Configuration Info */}
      <div className="glass-card p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Alert Configuration</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
          <div className="p-4 rounded-xl bg-gray-800/40">
            <p className="text-gray-400 text-xs uppercase tracking-wider mb-2">Channel</p>
            <div className="flex gap-2">
              <span className="px-3 py-1 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20 text-xs">
                📧 Email (Gmail)
              </span>
            </div>
          </div>
          <div className="p-4 rounded-xl bg-gray-800/40">
            <p className="text-gray-400 text-xs uppercase tracking-wider mb-2">Triggers</p>
            <div className="flex flex-wrap gap-2">
              <span className="px-2 py-0.5 rounded text-xs bg-red-500/10 text-red-400">Critical</span>
              <span className="px-2 py-0.5 rounded text-xs bg-orange-500/10 text-orange-400">High</span>
              <span className="px-2 py-0.5 rounded text-xs bg-yellow-500/10 text-yellow-400">Medium</span>
            </div>
          </div>
          <div className="p-4 rounded-xl bg-gray-800/40">
            <p className="text-gray-400 text-xs uppercase tracking-wider mb-2">Deduplication</p>
            <p className="text-white">One alert per species per video</p>
          </div>
          <div className="p-4 rounded-xl bg-gray-800/40">
            <p className="text-gray-400 text-xs uppercase tracking-wider mb-2">Includes</p>
            <p className="text-white">Detection image, GPS, safety advice, fire spread prediction</p>
          </div>
          <div className="p-4 rounded-xl bg-gray-800/40">
            <p className="text-gray-400 text-xs uppercase tracking-wider mb-2">Audio Alerts</p>
            <p className="text-white">Gunshot, fire crackling, vehicle engine, chainsaw</p>
          </div>
          <div className="p-4 rounded-xl bg-gray-800/40">
            <p className="text-gray-400 text-xs uppercase tracking-wider mb-2">Fire Prediction</p>
            <p className="text-white">Weather API + Rothermel spread model (wind, humidity)</p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Alerts
