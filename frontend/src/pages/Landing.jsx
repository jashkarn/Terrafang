import React, { useState, useEffect } from 'react'
import { Eye, Flame, Headphones, Mail, Brain, ArrowRight, Zap } from 'lucide-react'

function Landing({ onEnter }) {
  const [visible, setVisible] = useState(false)
  const [featuresVisible, setFeaturesVisible] = useState(false)
  const [statsVisible, setStatsVisible] = useState(false)

  useEffect(() => {
    setTimeout(() => setVisible(true), 200)
    setTimeout(() => setStatsVisible(true), 1000)
    setTimeout(() => setFeaturesVisible(true), 1500)
  }, [])

  const features = [
    { icon: Eye, title: 'Vision AI', desc: 'YOLOv8x — 80+ species with GPU acceleration', color: 'from-green-500 to-green-600' },
    { icon: Flame, title: 'Fire & Smoke', desc: 'YOLOv11 trained on 21,527 wildfire images', color: 'from-orange-500 to-red-600' },
    { icon: Headphones, title: 'Audio Intelligence', desc: 'PANNs CNN14 — gunshots, chainsaw, 527 classes', color: 'from-purple-500 to-violet-600' },
    { icon: Brain, title: 'CLIP Zero-Shot', desc: 'Type any species — open-vocabulary detection', color: 'from-blue-500 to-cyan-600' },
    { icon: Zap, title: 'Predictive Fire', desc: 'Weather API + Rothermel spread model', color: 'from-yellow-500 to-orange-600' },
    { icon: Mail, title: 'Smart Alerts', desc: 'Email with image, GPS, fire prediction', color: 'from-pink-500 to-rose-600' },
  ]

  const stats = [
    { value: '95.7%', label: 'Audio Accuracy' },
    { value: '50+', label: 'FPS Detection' },
    { value: '527', label: 'Sound Classes' },
    { value: '80+', label: 'Species' },
  ]

  return (
    <div className="min-h-screen w-full bg-gray-950 relative overflow-hidden flex items-center justify-center">
      {/* === ANIMATED JUNGLE SCENE BACKGROUND === */}
      <div className="absolute inset-0">
        {/* Night sky */}
        <div className="absolute inset-0 bg-gradient-to-b from-[#0a1628] via-gray-950 to-[#071a0f]" />

        {/* Stars */}
        {[...Array(40)].map((_, i) => (
          <div key={i} className="absolute w-[2px] h-[2px] bg-white rounded-full animate-pulse"
            style={{ top: `${Math.random() * 35}%`, left: `${Math.random() * 100}%`, opacity: Math.random() * 0.3, animationDelay: `${Math.random() * 4}s`, animationDuration: `${2 + Math.random() * 4}s` }} />
        ))}

        {/* Moon */}
        <div className="absolute top-[6%] right-[12%] w-14 h-14 rounded-full bg-yellow-100/5 shadow-[0_0_80px_30px_rgba(253,224,71,0.03)]" />

        {/* Far mountains */}
        <svg className="absolute bottom-0 left-0 w-full h-[50%]" viewBox="0 0 1400 500" preserveAspectRatio="none">
          <path d="M0 500 L0 320 Q80 280 160 300 Q280 240 360 270 Q480 200 560 240 Q680 160 760 200 Q880 130 960 170 Q1080 100 1160 150 Q1280 120 1400 160 L1400 500Z" fill="#052e16" opacity="0.5"/>
        </svg>

        {/* Trees layer */}
        <svg className="absolute bottom-0 left-0 w-full h-[40%]" viewBox="0 0 1400 400" preserveAspectRatio="none">
          <path d="M0 400 L0 350 Q20 300 40 330 L40 280 Q50 250 60 270 L60 240 Q70 210 80 230 L100 230 Q110 210 120 240 L120 270 Q130 250 140 280 L140 330 Q160 300 180 350 L180 400Z" fill="#0a3d1e" opacity="0.7"/>
          <path d="M200 400 L200 310 Q220 270 240 300 L240 260 Q250 230 260 250 L280 250 Q290 230 300 260 L300 300 Q320 270 340 310 L340 400Z" fill="#0a3d1e" opacity="0.6"/>
          <path d="M1100 400 L1100 320 Q1120 280 1140 310 L1140 270 Q1150 240 1160 260 L1180 260 Q1190 240 1200 270 L1200 310 Q1220 280 1240 320 L1240 400Z" fill="#0a3d1e" opacity="0.7"/>
          <path d="M1280 400 L1280 340 Q1295 310 1310 330 L1310 300 Q1320 275 1330 295 L1345 295 Q1355 275 1365 300 L1365 330 Q1380 310 1400 340 L1400 400Z" fill="#0a3d1e" opacity="0.6"/>
        </svg>

        {/* Ground */}
        <div className="absolute bottom-0 left-0 right-0 h-[12%] bg-gradient-to-t from-[#0a2615] to-transparent" />

        {/* === AI DETECTION VISUAL (left side - radar/scanning) === */}
        <div className="absolute bottom-[10%] left-[3%] sm:left-[6%] w-52 sm:w-64 h-52 sm:h-64 opacity-70">
          {/* Radar circles */}
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="w-full h-full rounded-full border border-green-500/20 animate-ping" style={{ animationDuration: '4s' }} />
          </div>
          <div className="absolute inset-4 flex items-center justify-center">
            <div className="w-full h-full rounded-full border border-green-500/15 animate-ping" style={{ animationDuration: '4s', animationDelay: '1s' }} />
          </div>
          <div className="absolute inset-8 flex items-center justify-center">
            <div className="w-full h-full rounded-full border border-green-500/10 animate-ping" style={{ animationDuration: '4s', animationDelay: '2s' }} />
          </div>
          {/* Center dot */}
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-green-500 shadow-lg shadow-green-500/50">
            <div className="absolute inset-0 rounded-full bg-green-500 animate-ping" />
          </div>
          {/* Radar sweep line */}
          <div className="absolute top-1/2 left-1/2 w-1/2 h-[2px] bg-gradient-to-r from-green-500/60 to-transparent origin-left animate-radar-sweep" />
          {/* Detection brackets */}
          <svg className="absolute top-[20%] left-[55%] w-10 h-10 animate-pulse" viewBox="0 0 40 40" style={{ animationDuration: '2s' }}>
            <path d="M2 12 L2 2 L12 2" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.7"/>
            <path d="M28 2 L38 2 L38 12" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.7"/>
            <path d="M38 28 L38 38 L28 38" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.7"/>
            <path d="M12 38 L2 38 L2 28" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.7"/>
          </svg>
          <svg className="absolute top-[45%] left-[25%] w-8 h-8 animate-pulse" viewBox="0 0 40 40" style={{ animationDuration: '2.5s', animationDelay: '0.5s' }}>
            <path d="M2 12 L2 2 L12 2" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.5"/>
            <path d="M28 2 L38 2 L38 12" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.5"/>
            <path d="M38 28 L38 38 L28 38" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.5"/>
            <path d="M12 38 L2 38 L2 28" fill="none" stroke="#22c55e" strokeWidth="2.5" opacity="0.5"/>
          </svg>
        </div>

        {/* === WILDFIRE + SMOKE (right side, big) === */}
        <div className="absolute bottom-[5%] right-[3%] sm:right-[6%]">
          {/* Smoke cloud rising */}
          <div className="absolute -top-20 left-1/2 -translate-x-1/2 w-24 h-24 rounded-full bg-gray-500/10 blur-2xl animate-smoke-rise" />
          <div className="absolute -top-32 left-1/3 w-16 h-16 rounded-full bg-gray-400/8 blur-xl animate-smoke-rise" style={{ animationDelay: '1s' }} />
          <div className="absolute -top-14 right-1/4 w-12 h-12 rounded-full bg-gray-400/6 blur-lg animate-smoke-rise" style={{ animationDelay: '0.5s' }} />

          {/* Big fire */}
          <svg width="100" height="130" viewBox="0 0 60 80" className="animate-fire-dance">
            <path d="M30 2 Q42 20 36 38 Q48 26 42 50 Q54 38 48 62 Q54 72 30 77 Q6 72 12 62 Q6 38 18 50 Q12 26 24 38 Q18 20 30 2Z" fill="#ef4444" opacity="0.7">
              <animate attributeName="d" dur="2s" repeatCount="indefinite"
                values="M30 2 Q42 20 36 38 Q48 26 42 50 Q54 38 48 62 Q54 72 30 77 Q6 72 12 62 Q6 38 18 50 Q12 26 24 38 Q18 20 30 2Z;
                        M30 5 Q40 18 34 36 Q46 24 40 48 Q52 36 46 60 Q52 70 30 75 Q8 70 14 60 Q4 36 16 48 Q10 24 22 36 Q16 18 30 5Z;
                        M30 2 Q42 20 36 38 Q48 26 42 50 Q54 38 48 62 Q54 72 30 77 Q6 72 12 62 Q6 38 18 50 Q12 26 24 38 Q18 20 30 2Z"/>
            </path>
            <path d="M30 18 Q38 32 34 44 Q42 38 36 56 Q42 64 30 68 Q18 64 24 56 Q18 38 26 44 Q22 32 30 18Z" fill="#fbbf24" opacity="0.9">
              <animate attributeName="opacity" dur="0.8s" repeatCount="indefinite" values="0.9;1;0.9"/>
            </path>
            <path d="M30 30 Q34 40 32 48 Q36 45 33 55 Q36 58 30 60 Q24 58 27 55 Q24 45 28 48 Q26 40 30 30Z" fill="#fef3c7" opacity="0.8">
              <animate attributeName="opacity" dur="0.6s" repeatCount="indefinite" values="0.8;1;0.8"/>
            </path>
          </svg>

          {/* Fire glow on ground */}
          <div className="absolute -bottom-3 left-1/2 -translate-x-1/2 w-32 h-8 bg-orange-500/20 rounded-full blur-xl" />
          <div className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-20 h-4 bg-yellow-500/15 rounded-full blur-lg" />

          {/* Burning trees near fire */}
          <svg className="absolute -left-12 bottom-0" width="30" height="60" viewBox="0 0 30 60">
            <rect x="12" y="20" width="6" height="40" fill="#451a03" opacity="0.8"/>
            <path d="M15 0 Q25 10 20 20 Q28 15 22 25 Q28 22 24 30 Q20 35 15 35 Q10 35 6 30 Q2 22 8 25 Q2 15 10 20 Q5 10 15 0Z" fill="#92400e" opacity="0.6"/>
          </svg>
          <svg className="absolute -right-8 bottom-0" width="25" height="50" viewBox="0 0 30 60">
            <rect x="12" y="22" width="5" height="38" fill="#451a03" opacity="0.7"/>
            <path d="M14 5 Q22 12 18 20 Q24 16 20 24 Q24 22 21 28 Q18 32 14 32 Q10 32 7 28 Q4 22 8 24 Q4 16 10 20 Q6 12 14 5Z" fill="#92400e" opacity="0.5"/>
          </svg>
        </div>

        {/* === Birds flying === */}
        <svg className="absolute top-[18%] animate-birds-fly" viewBox="0 0 60 20" width="40" height="14">
          <path d="M10 10 Q7 6 2 8 Q7 7 10 10 Q13 7 18 8 Q13 6 10 10Z" fill="white" opacity="0.15"/>
          <path d="M30 7 Q27 3 22 5 Q27 4 30 7 Q33 4 38 5 Q33 3 30 7Z" fill="white" opacity="0.12"/>
          <path d="M50 12 Q47 8 42 10 Q47 9 50 12 Q53 9 58 10 Q53 8 50 12Z" fill="white" opacity="0.1"/>
        </svg>

        {/* === Surveillance Drones === */}
        {/* Drone 1 — patrolling left to right */}
        <svg className="absolute top-[12%] animate-drone-1" viewBox="0 0 60 30" width="55" height="28">
          {/* Body */}
          <rect x="22" y="12" width="16" height="8" rx="3" fill="#22c55e" opacity="0.9"/>
          {/* Arms */}
          <line x1="10" y1="14" x2="22" y2="14" stroke="#22c55e" strokeWidth="2" opacity="0.8"/>
          <line x1="38" y1="14" x2="50" y2="14" stroke="#22c55e" strokeWidth="2" opacity="0.8"/>
          {/* Rotors */}
          <ellipse cx="8" cy="12" rx="8" ry="2.5" fill="#22c55e" opacity="0.5" className="animate-rotor"/>
          <ellipse cx="52" cy="12" rx="8" ry="2.5" fill="#22c55e" opacity="0.5" className="animate-rotor"/>
          {/* Camera */}
          <circle cx="30" cy="22" r="3.5" fill="#22c55e" opacity="0.9"/>
          <circle cx="30" cy="22" r="1.5" fill="white" opacity="1"/>
          {/* Blinking light */}
          <circle cx="30" cy="10" r="2" fill="#ef4444">
            <animate attributeName="opacity" values="1;0.1;1" dur="1.2s" repeatCount="indefinite"/>
          </circle>
          {/* Glow under drone */}
          <ellipse cx="30" cy="28" rx="12" ry="3" fill="#22c55e" opacity="0.15"/>
        </svg>

        {/* Drone 2 — patrolling right to left */}
        <svg className="absolute top-[22%] animate-drone-2" viewBox="0 0 50 25" width="45" height="22">
          <rect x="18" y="10" width="14" height="6" rx="2" fill="#22c55e" opacity="0.7"/>
          <line x1="8" y1="11" x2="18" y2="11" stroke="#22c55e" strokeWidth="1.5" opacity="0.7"/>
          <line x1="32" y1="11" x2="42" y2="11" stroke="#22c55e" strokeWidth="1.5" opacity="0.7"/>
          <ellipse cx="6" cy="9" rx="7" ry="2" fill="#22c55e" opacity="0.4" className="animate-rotor"/>
          <ellipse cx="44" cy="9" rx="7" ry="2" fill="#22c55e" opacity="0.4" className="animate-rotor"/>
          <circle cx="25" cy="18" r="2.5" fill="#22c55e" opacity="0.8"/>
          <circle cx="25" cy="18" r="1" fill="white" opacity="0.9"/>
          <circle cx="25" cy="8" r="1.5" fill="#ef4444">
            <animate attributeName="opacity" values="0.9;0;0.9" dur="1.5s" repeatCount="indefinite"/>
          </circle>
        </svg>

        {/* Drone 3 — hovering near elephant */}
        <svg className="absolute top-[32%] left-[22%] animate-drone-hover" viewBox="0 0 40 20" width="36" height="18">
          <rect x="14" y="8" width="12" height="5" rx="2" fill="#22c55e" opacity="0.8"/>
          <line x1="6" y1="9" x2="14" y2="9" stroke="#22c55e" strokeWidth="1.5" opacity="0.7"/>
          <line x1="26" y1="9" x2="34" y2="9" stroke="#22c55e" strokeWidth="1.5" opacity="0.7"/>
          <ellipse cx="5" cy="7" rx="5" ry="2" fill="#22c55e" opacity="0.4" className="animate-rotor"/>
          <ellipse cx="35" cy="7" rx="5" ry="2" fill="#22c55e" opacity="0.4" className="animate-rotor"/>
          <circle cx="20" cy="14" r="2.5" fill="#22c55e" opacity="0.9"/>
          <circle cx="20" cy="14" r="1" fill="white" opacity="1"/>
          {/* Scanning beam */}
          <path d="M20 16 L14 30 L26 30 Z" fill="#22c55e" opacity="0.12"/>
          <circle cx="20" cy="6" r="1.5" fill="#ef4444">
            <animate attributeName="opacity" values="1;0.1;1" dur="0.8s" repeatCount="indefinite"/>
          </circle>
        </svg>

        {/* Green scanning line */}
        <div className="absolute top-0 left-0 right-0 h-[1px] bg-gradient-to-r from-transparent via-green-500/30 to-transparent animate-scan-slow" />
      </div>

      {/* === MAIN CONTENT === */}
      <div className="relative z-10 w-full max-w-5xl mx-auto px-6 py-10">
        {/* Hero */}
        <div className={`text-center transition-all duration-1000 ease-out ${visible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-12'}`}>
          {/* Logo */}
          <div className="flex justify-center mb-8">
            <div className="relative">
              <div className="w-20 h-20 sm:w-24 sm:h-24 rounded-2xl bg-gradient-to-br from-green-500 to-green-700 flex items-center justify-center shadow-2xl shadow-green-500/25">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none">
                  <path d="M12 2L4 7V12C4 16.5 7.3 20.7 12 22C16.7 20.7 20 16.5 20 12V7L12 2Z" stroke="white" strokeWidth="1.5" fill="rgba(255,255,255,0.1)"/>
                  <path d="M9 10C9 10 10 13 12 15C14 13 15 10 15 10" stroke="white" strokeWidth="2" strokeLinecap="round"/>
                  <circle cx="9" cy="10" r="1" fill="white"/>
                  <circle cx="15" cy="10" r="1" fill="white"/>
                </svg>
              </div>
              <div className="absolute inset-0 rounded-2xl border-2 border-green-500/20 animate-ping" style={{ animationDuration: '3s' }} />
            </div>
          </div>

          {/* Title */}
          <h1 className="text-5xl sm:text-6xl lg:text-8xl font-black text-white tracking-tight leading-none">
            Terra<span className="text-transparent bg-clip-text bg-gradient-to-r from-green-400 to-green-500">fang</span>
          </h1>
          <p className="text-lg sm:text-xl text-gray-300 mt-5 font-light">
            Multi-Modal Wildlife Intelligence Platform
          </p>
          <p className="text-xs sm:text-sm text-gray-600 mt-2 flex items-center justify-center gap-3">
            <span className="w-8 h-[1px] bg-gray-700" />
            Vision + Audio + Fire + Predictive Analytics
            <span className="w-8 h-[1px] bg-gray-700" />
          </p>

          {/* CTA */}
          <div className="mt-10 flex justify-center">
            <button onClick={onEnter}
              className="group relative px-8 sm:px-10 py-4 sm:py-5 bg-gradient-to-r from-green-500 to-green-600 text-white font-bold rounded-2xl shadow-2xl shadow-green-500/20 hover:shadow-green-500/40 hover:scale-105 active:scale-95 transition-all duration-300 text-base sm:text-lg overflow-hidden">
              <span className="relative z-10 flex items-center gap-3">
                Get Started
                <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
              </span>
              <div className="absolute inset-0 bg-gradient-to-r from-green-400 to-green-500 opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
            </button>
          </div>
        </div>

        {/* Stats */}
        <div className={`mt-12 grid grid-cols-2 sm:grid-cols-4 gap-3 transition-all duration-1000 ${statsVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          {stats.map((stat) => (
            <div key={stat.label} className="text-center p-3 sm:p-4 rounded-xl bg-gray-900/50 border border-gray-800/40 backdrop-blur-sm">
              <p className="text-xl sm:text-2xl font-black text-green-400">{stat.value}</p>
              <p className="text-[10px] text-gray-500 mt-1 uppercase tracking-wider">{stat.label}</p>
            </div>
          ))}
        </div>

        {/* Features */}
        <div className={`mt-10 transition-all duration-1000 ${featuresVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-8'}`}>
          <p className="text-center text-[10px] text-gray-600 uppercase tracking-[0.2em] mb-5">Powered By</p>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 sm:gap-3">
            {features.map((feat) => (
              <div key={feat.title} className="group p-4 rounded-xl bg-gray-900/40 border border-gray-800/40 backdrop-blur-sm hover:border-green-500/20 transition-all duration-300">
                <div className={`w-9 h-9 rounded-lg bg-gradient-to-br ${feat.color} flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform`}>
                  <feat.icon className="w-4 h-4 text-white" />
                </div>
                <p className="text-xs sm:text-sm font-bold text-white mt-3">{feat.title}</p>
                <p className="text-[10px] sm:text-[11px] text-gray-500 mt-1 leading-relaxed">{feat.desc}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Footer */}
        <div className={`mt-10 text-center transition-all duration-1000 delay-500 ${featuresVisible ? 'opacity-100' : 'opacity-0'}`}>
          <p className="text-sm text-gray-400 flex items-center justify-center gap-2">
            <span className="w-10 h-[1px] bg-gray-600" />
            Built by <span className="text-white font-medium">Jashkarn Singh</span>
            <span className="w-10 h-[1px] bg-gray-600" />
          </p>
        </div>
      </div>

      {/* CSS Animations */}
      <style>{`
        @keyframes elephant-breathe {
          0%, 100% { transform: translateY(0) scale(1); }
          50% { transform: translateY(-3px) scale(1.01); }
        }
        @keyframes trunk-wave {
          0%, 100% { d: path("M150 90 Q162 70 158 50 Q155 35 148 22"); }
          50% { d: path("M150 90 Q165 65 162 45 Q158 30 152 18"); }
        }
        @keyframes fire-dance {
          0%, 100% { transform: scaleY(1) scaleX(1); }
          25% { transform: scaleY(1.05) scaleX(0.97); }
          50% { transform: scaleY(0.95) scaleX(1.03); }
          75% { transform: scaleY(1.03) scaleX(0.98); }
        }
        @keyframes smoke-rise {
          0% { transform: translateY(0) scale(1); opacity: 0.1; }
          100% { transform: translateY(-30px) scale(2); opacity: 0; }
        }
        @keyframes birds-fly {
          0% { transform: translateX(-100px); opacity: 0; }
          10% { opacity: 0.15; }
          90% { opacity: 0.15; }
          100% { transform: translateX(calc(100vw + 100px)); opacity: 0; }
        }
        @keyframes scan-slow {
          0% { transform: translateY(0); }
          100% { transform: translateY(100vh); }
        }
        @keyframes radar-sweep {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
        @keyframes drone-patrol {
          0% { left: -60px; }
          100% { left: calc(100% + 60px); }
        }
        @keyframes drone-patrol-reverse {
          0% { right: -60px; }
          100% { right: calc(100% + 60px); }
        }
        @keyframes drone-hover {
          0%, 100% { transform: translateY(0) translateX(0); }
          25% { transform: translateY(-5px) translateX(3px); }
          50% { transform: translateY(-2px) translateX(-3px); }
          75% { transform: translateY(-6px) translateX(2px); }
        }
        @keyframes rotor-spin {
          0% { transform: scaleX(1); }
          50% { transform: scaleX(0.3); }
          100% { transform: scaleX(1); }
        }
        .animate-fire-dance { animation: fire-dance 1.5s ease-in-out infinite; }
        .animate-smoke-rise { animation: smoke-rise 3s ease-out infinite; }
        .animate-birds-fly { animation: birds-fly 15s linear infinite; }
        .animate-scan-slow { animation: scan-slow 10s linear infinite; }
        .animate-radar-sweep { animation: radar-sweep 3s linear infinite; }
        .animate-drone-1 { animation: drone-patrol 12s linear infinite; }
        .animate-drone-2 { animation: drone-patrol-reverse 16s linear infinite; }
        .animate-drone-hover { animation: drone-hover 3s ease-in-out infinite; }
        .animate-rotor { animation: rotor-spin 0.15s linear infinite; }
      `}</style>
    </div>
  )
}

export default Landing
