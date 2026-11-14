# MCP Technical Voice & Text Agent - Frontend Architecture

A modern, high-performance web frontend interface built with **React**, **HTML5**, **Tailwind CSS**, and **JavaScript** for the MCP Technical Voice Agent.

---

## 🌟 Key Features

1. **Voice Input (Speech-to-Text):**
   - Direct browser microphone recording using standard Web `MediaRecorder` API.
   - Live recording timer and glowing waveform animation.
   - Uploads audio directly to backend Faster-Whisper model via `/api/audio/stt`.

2. **Voice Output (Text-to-Speech):**
   - **Auto-Voice Mode:** When toggled ON (in the header), the agent automatically synthesizes and speaks answers out loud as soon as generated.
   - **On-Demand Speaker Button:** Each agent reply includes a "Listen" (🔊) button to replay speech anytime.
   - Seamlessly uses local neural **Piper TTS** (`/api/audio/tts`) with automatic fallback to browser Web Speech API.

3. **Text Chat & RAG Document Retrieval:**
   - Full Markdown support (code blocks, syntax highlighting, bullet points, tables).
   - Expandable source citation cards showing chunk breadcrumbs, document path, and cosine similarity confidence scores.

4. **Dynamic Sidebar & Question-Based History:**
   - Conversation sessions are created and named dynamically according to the user's initial question.
   - Full persistence in `localStorage` — past sessions and conversations remain intact across page reloads.
   - Session switching, "+ New Conversation" trigger, and deletion with safety confirmations.

---

## 📁 Architecture Overview

```
frontend/
├── index.html                   # Base HTML5 entry point + Tailwind & Font loader
├── package.json                 # Dependency manifests
├── README.md                    # Documentation & setup instructions
│
├── css/
│   └── style.css                # Custom scrollbars, glowing voice waves & markdown styles
│
└── js/
    ├── app.js                   # Root React Application component & main state coordinator
    │
    ├── components/
    │   ├── Header.js            # App header, backend health indicator & Auto-Voice toggle
    │   ├── Sidebar.js           # Session history list, new chat button & search filter
    │   ├── ChatArea.js          # Message scroll view, prompt starter suggestions & typing loaders
    │   ├── ChatInput.js         # Auto-resizing textarea, Enter-to-send, and voice trigger
    │   ├── MessageItem.js       # User/Agent bubbles, markdown renderer & source citations
    │   ├── VoiceRecorder.js     # Mic recording visualizer, timer, cancel & finish actions
    │   └── AudioPlayer.js       # TTS playback controller with animated equalizer bars
    │
    ├── services/
    │   ├── api.js               # Backend base URL and health check utility
    │   ├── chatService.js       # /api/chat and /api/chat/stream HTTP connectors
    │   └── audioService.js      # /api/audio/stt (Whisper) & /api/audio/tts (Piper)
    │
    └── utils/
        ├── storage.js           # LocalStorage CRUD & smart title generation from questions
        └── audioUtils.js        # MediaRecorder manager & Web Speech API fallbacks
```

---

## 🚀 How to Run the Frontend

### Option 1: Direct in Browser (Zero Install Required)
Simply double click or open `frontend/index.html` in any modern browser (Chrome, Edge, Firefox, Brave).

### Option 2: Run via Local Static Server
You can serve the `frontend` directory using any local web server:

```powershell
# Using Python
python -m http.server 3000 --directory frontend

# Open in browser:
http://localhost:3000
```

### Option 3: Direct FastAPI Integration
The FastAPI backend (`server/app.py`) can also serve this frontend statically by adding:
```python
from fastapi.staticfiles import StaticFiles
app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")
```
Then visit: `http://localhost:8000/app`

---

## 🔗 Backend API Connections

- `GET  /api/health`    - Checks LiveKit, Qdrant vector DB & neural voice models.
- `POST /api/chat`      - Retrieves RAG chunks from Qdrant and generates LLM answer via Groq.
- `POST /api/audio/stt` - Transcribes microphone audio using Faster-Whisper.
- `POST /api/audio/tts` - Synthesizes realistic spoken speech via Piper neural voice.
