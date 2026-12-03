import React, { useState, useRef, useEffect } from 'react'
import { MessageCircle, Send, Bot, User, Trash2, Sparkles, Info } from 'lucide-react'
import axios from 'axios'

function Chatbot() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: `🌿 **Welcome to the Wildlife Safety Assistant!**\n\nI can help you with:\n\n1. 🐾 Species-specific safety guidelines\n2. 🚨 Emergency actions during wildlife encounters\n3. 🛡️ Prevention and deterrence tips\n4. 🏥 First aid for animal-related injuries\n\nTry asking: "What should I do if I see a leopard?" or "How to keep elephants away from crops?"\n\nType a species name or your question below.`,
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [speciesContext, setSpeciesContext] = useState('')
  const [sessionId] = useState(() => `session_${Date.now()}`)
  const messagesEndRef = useRef(null)

  const quickActions = [
    { label: '🐻 Bear Safety', query: 'bear' },
    { label: '🐘 Elephant Safety', query: 'elephant' },
    { label: '🐅 Tiger Safety', query: 'tiger' },
    { label: '🐆 Leopard Safety', query: 'leopard' },
    { label: '🐗 Wild Boar', query: 'wild boar' },
    { label: '🐍 Snake Safety', query: 'snake' },
    { label: '🐊 Crocodile', query: 'crocodile' },
    { label: '🐺 Wolf Safety', query: 'wolf' },
    { label: '🐒 Monkey', query: 'monkey' },
    { label: '🏥 First Aid', query: 'What first aid should I give for an animal attack?' },
    { label: '🛡️ Prevention', query: 'How to prevent wildlife from entering my village?' },
    { label: '👧 Child Safety', query: 'How to keep children safe from wildlife?' },
  ]

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text = input) => {
    if (!text.trim()) return

    const userMsg = { role: 'user', content: text }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)

    try {
      const response = await axios.post('/api/chat', {
        message: text,
        session_id: sessionId,
        species_context: speciesContext || null,
      })

      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: response.data.response,
          ai_powered: response.data.ai_powered,
        },
      ])
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: '⚠️ Sorry, I encountered an error. Please try again. If the issue persists, contact support.',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const clearChat = async () => {
    try {
      await axios.delete(`/api/chat/history/${sessionId}`)
    } catch (err) {
      // Ignore
    }
    setMessages([
      {
        role: 'assistant',
        content: '🌿 Chat cleared. How can I help you with wildlife safety?',
      },
    ])
  }

  const formatMessage = (content) => {
    // Basic markdown-like formatting
    return content
      .split('\n')
      .map((line, i) => {
        // Bold
        line = line.replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
        // Headers with emoji
        if (line.startsWith('##')) {
          return `<h3 class="text-white font-semibold text-base mt-3 mb-1">${line.replace('##', '').trim()}</h3>`
        }
        // Numbered list
        if (/^\s*\d+\./.test(line)) {
          return `<div class="ml-2 py-0.5">${line}</div>`
        }
        // Empty line
        if (line.trim() === '') {
          return '<br/>'
        }
        return `<div class="py-0.5">${line}</div>`
      })
      .join('')
  }

  return (
    <div className="h-[calc(100vh-10rem)] flex flex-col animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <MessageCircle className="w-7 h-7 text-green-500" />
            Wildlife Safety Assistant
          </h1>
          <p className="text-gray-500 text-sm mt-1">
            AI-powered safety guidelines for human-wildlife encounters
          </p>
        </div>
        <button onClick={clearChat} className="btn-secondary flex items-center gap-2 text-sm">
          <Trash2 className="w-4 h-4" />
          Clear
        </button>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex gap-4 min-h-0">
        {/* Chat Messages */}
        <div className="flex-1 flex flex-col glass-card overflow-hidden">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((msg, i) => (
              <div
                key={i}
                className={`flex gap-3 animate-slide-up ${msg.role === 'user' ? 'justify-end' : ''}`}
              >
                {msg.role === 'assistant' && (
                  <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500 to-emerald-600 flex items-center justify-center flex-shrink-0">
                    <Bot className="w-4 h-4 text-white" />
                  </div>
                )}
                <div
                  className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === 'user'
                      ? 'bg-green-600/20 border border-green-500/30 text-green-100'
                      : 'bg-gray-800/60 border border-gray-700/50 text-gray-300'
                  }`}
                >
                  <div dangerouslySetInnerHTML={{ __html: formatMessage(msg.content) }} />
                  {msg.ai_powered !== undefined && (
                    <div className="flex items-center gap-1 mt-2 text-[10px] text-gray-500">
                      <Sparkles className="w-3 h-3" />
                      {msg.ai_powered ? 'Gemini AI' : 'Local Knowledge Base'}
                    </div>
                  )}
                </div>
                {msg.role === 'user' && (
                  <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
                    <User className="w-4 h-4 text-white" />
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-500 to-emerald-600 flex items-center justify-center">
                  <Bot className="w-4 h-4 text-white" />
                </div>
                <div className="bg-gray-800/60 border border-gray-700/50 rounded-2xl px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-green-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <div className="w-2 h-2 bg-green-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <div className="w-2 h-2 bg-green-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Species Context */}
          {speciesContext && (
            <div className="px-4 py-2 border-t border-gray-800/50 bg-green-500/5">
              <div className="flex items-center gap-2 text-xs text-green-400">
                <Info className="w-3 h-3" />
                Context: Discussing <span className="font-medium capitalize">{speciesContext}</span>
                <button 
                  onClick={() => setSpeciesContext('')} 
                  className="ml-auto text-gray-500 hover:text-white"
                >
                  ✕
                </button>
              </div>
            </div>
          )}

          {/* Input */}
          <div className="p-4 border-t border-gray-800/50">
            <form
              onSubmit={(e) => { e.preventDefault(); sendMessage() }}
              className="flex gap-2"
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about wildlife safety..."
                className="input-field flex-1"
                disabled={loading}
              />
              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="btn-primary px-4 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send className="w-5 h-5" />
              </button>
            </form>
          </div>
        </div>

        {/* Quick Actions Sidebar */}
        <div className="hidden lg:block w-64 space-y-2">
          <div className="glass-card p-4">
            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
              Quick Topics
            </h3>
            <div className="space-y-1.5">
              {quickActions.map(({ label, query }) => (
                <button
                  key={label}
                  onClick={() => sendMessage(query)}
                  disabled={loading}
                  className="w-full text-left px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-gray-800/50 transition-colors disabled:opacity-50"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Chatbot
