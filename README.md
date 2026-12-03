# 🐾 AI-Powered Wild Animal Detection and Alert System

> Real-time wildlife detection using YOLOv8, automated SMS/WhatsApp alerts via Twilio, and an AI-powered safety chatbot with species-specific survival guidelines.

## Features

- **Real-Time Species Detection** — YOLOv8 deep learning model processes uploaded video feeds to identify and classify dangerous wildlife with confidence thresholding.
- **Automated Multi-Channel Alerts** — Instant SMS and WhatsApp notifications via Twilio to registered villagers and forest rangers when a threat is verified.
- **Context-Aware Safety Chatbot** — Google Gemini-powered chatbot provides real-time, species-specific safety guidelines with a comprehensive local knowledge fallback.
- **False-Alarm Filtration** — Confidence thresholding ensures alerts are only triggered for confirmed wildlife detections.
- **Incident Logging & Analytics** — Timestamped detection images, species distribution charts, threat-level breakdowns, and daily activity trends.
- **Modern Web Interface** — Dark-themed, responsive React UI with real-time WebSocket updates, drag-and-drop video upload, and interactive dashboards.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| AI/ML Detection | YOLOv8 (Ultralytics) |
| Backend | Python, FastAPI, WebSocket |
| Frontend | React 18, Tailwind CSS, Recharts |
| Alerts | Twilio (SMS + WhatsApp) |
| Chatbot | Google Gemini AI + Local Knowledge Base |
| Database | SQLite (async via SQLAlchemy) |
| Video Processing | OpenCV |

## Project Structure

```
project/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI app, routes, WebSocket
│   │   ├── config.py        # Settings and environment config
│   │   ├── detection.py     # YOLOv8 detection engine
│   │   ├── alerts.py        # Twilio SMS/WhatsApp alerts
│   │   ├── chatbot.py       # Gemini AI safety chatbot
│   │   └── database.py      # SQLAlchemy models & operations
│   ├── run.py               # Server entry point
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Main app with routing
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Detection.jsx
│   │   │   ├── Chatbot.jsx
│   │   │   ├── Analytics.jsx
│   │   │   ├── Alerts.jsx
│   │   │   └── IncidentLog.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── start.sh                 # Full-stack startup
├── start_backend.sh         # Backend only
├── start_frontend.sh        # Frontend only
└── README.md
```

## Prerequisites

- **Python 3.9+** — Backend runtime
- **Node.js 18+** — Frontend tooling
- **pip** and **npm** — Package managers

## Quick Start

### 1. Clone and Configure

```bash
cd project/

# Copy environment template
cp backend/.env.example backend/.env
```

Edit `backend/.env` with your API keys (optional — system works without them in simulation mode):

```env
# Twilio (for real SMS/WhatsApp alerts)
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_PHONE_NUMBER=+1234567890
ALERT_RECIPIENTS=+919876543210,+919876543211

# Google Gemini (for AI chatbot)
GEMINI_API_KEY=your_gemini_key
```

### 2. Start Everything

```bash
# Start both backend and frontend
./start.sh
```

Or start them separately:

```bash
# Terminal 1 - Backend
./start_backend.sh

# Terminal 2 - Frontend
./start_frontend.sh
```

### 3. Manual Setup (if scripts don't work)

**Backend:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### 4. Access the Application

- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Documentation:** http://localhost:8000/docs

## How to Use

### Upload & Detect
1. Go to the **Detection** page
2. Drag and drop a video file (MP4, AVI, MOV, MKV, WebM)
3. Click **"Upload & Analyze"**
4. Click **"Start Detection"** to begin AI processing
5. Watch real-time annotated frames with bounding boxes and threat levels
6. View results summary when complete

### Safety Chatbot
1. Go to the **Safety Bot** page
2. Ask about any animal (e.g., "What should I do if I see a leopard?")
3. Use quick-action buttons for instant species-specific guidelines
4. The bot provides immediate actions, prevention measures, and deterrent methods

### View Analytics
- **Dashboard** — Overview stats, species distribution, system status
- **Analytics** — Bar charts, pie charts, daily activity trends
- **Incidents** — Full detection history with filtering, pagination, and evidence images
- **Alerts** — Alert dispatch history and test alerts

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload video file |
| POST | `/api/process/{video_id}` | Start detection |
| GET | `/api/process/{video_id}/status` | Check processing status |
| GET | `/api/incidents` | Query detection incidents |
| GET | `/api/analytics` | Get analytics data |
| POST | `/api/chat` | Send chatbot message |
| GET | `/api/alerts/history` | Alert dispatch log |
| POST | `/api/alerts/test` | Send test alert |
| WS | `/ws/detection/{video_id}` | Real-time detection stream |

Full interactive docs at: http://localhost:8000/docs

## Configuration

### Detection Settings
- `CONFIDENCE_THRESHOLD` — Minimum confidence for detections (default: 0.45)
- `YOLO_MODEL_PATH` — YOLOv8 model file (default: yolov8n.pt, auto-downloads)

### Supported Animals
Bear, Elephant, Tiger, Lion, Leopard, Wolf, Wild Boar, Snake, Crocodile, Hyena, Rhino, Buffalo, Wild Dog, Monkey, and more via COCO class mapping.

### Threat Levels
- **Critical** — Bear, Elephant, Tiger, Lion, Leopard, Crocodile, Rhino
- **High** — Wolf, Wild Boar, Snake, Hyena, Buffalo
- **Medium** — Wild Dog, Monkey, Wild Cat
- **Low** — Deer, Zebra, Giraffe, Bird

## Working Without API Keys

The system is fully functional without Twilio or Gemini API keys:
- **Alerts** run in simulation mode (logged locally, not sent)
- **Chatbot** uses the built-in knowledge base with detailed guidelines for 9+ species
- **Detection** works fully offline with the YOLOv8 model (auto-downloads on first run)

## Videos for Testing

You can test with any video containing animals. Try searching for:
- "Wildlife camera trap footage" on YouTube
- "Safari drive" recordings
- Any video with domestic animals (dogs, cats) will also be detected

## Notes

- The YOLOv8 model (~6MB) auto-downloads on first detection run
- Video processing speed depends on your hardware (GPU significantly faster)
- SQLite database is created automatically at `backend/wildlife_incidents.db`
- Uploaded videos and detection frames are stored in `backend/uploads/`

## License

This project is for educational/academic purposes.
