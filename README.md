# 🎙️ MCP AI Voice & Chat

Ek **RAG + Voice** based AI assistant jo **Model Context Protocol (MCP)** ke baare mein sawaalon ka jawab deta hai — text likh kar ya bol kar.

Knowledge source: **MCP Course PDF** (CampusX, ~244 pages). Assistant sirf us PDF ke context se jawab deta hai, isliye answers grounded rehte hain.

![Screenshot](screenshot.png)

---

## ✨ Features

- 💬 **Text chat** — sawaal type karo, answer pao
- 🎤 **Voice input** — mic click karo aur bolo (STT: `faster-whisper`)
- 🔊 **Voice output** — answer bol kar sunata hai (TTS: `piper`)
- 📚 **RAG** — PDF se relevant chunks nikal kar answer banata hai
- 🔎 **Context Sources** — har answer ke saath dikhta hai kaun se chunks use hue
- 🕘 **Chat history** — purani conversations search aur dobara open kar sakte ho
- 🛡️ **Safety** — input/output guardrails, PII handling, rate limiting

---

## 🧠 Yeh kaise kaam karta hai

```
User (text / voice)
        │
        ▼
 [faster-whisper STT]   ← sirf voice ke liye
        │
        ▼
 Input Guardrails + Rate Limiter
        │
        ▼
 Retriever  ──►  Vector DB (PDF chunks)
        │
        ▼
 LLM (context + question)
        │
        ▼
 Output Guardrails + PII check
        │
        ▼
 Answer (text)  ──►  [Piper TTS]  ──►  Audio
```

1. **Ingestion:** PDF ko chunks mein todkar embeddings banaye jate hain aur vector DB mein store hote hain.
2. **Query:** User ka sawaal (ya transcribed voice) aata hai.
3. **Retrieve:** Sabse relevant chunks nikalte hain.
4. **Generate:** LLM sirf un chunks ke basis par answer likhta hai.
5. **Speak:** Answer TTS se audio mein convert hota hai.

---

## 🛠️ Tech Stack

| Part | Tool |
|---|---|
| Backend | FastAPI (Python) |
| Orchestration | LangChain |
| Voice agent | LiveKit |
| Speech-to-Text | faster-whisper |
| Text-to-Speech | Piper |
| Retrieval | Vector DB + embeddings (RAG) |
| Frontend | HTML / CSS / JS chat UI |

---

## 📁 Project Structure

> Apne actual folders ke hisaab se adjust kar lena.

```
AI-Voice-Agent/
├── langchain_agent/     # RAG agent, retriever, prompts
├── backend/             # FastAPI app (API routes)
├── frontend/            # Chat UI
├── data/                # MCP course PDF
├── .env.example         # Environment variables template
├── requirements.txt
└── README.md
```

---

## 🚀 Setup & Run

### 1. Clone

```bash
git clone https://github.com/madan164k/AI-Voice-Agent.git
cd AI-Voice-Agent
```

### 2. Virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment variables

`.env.example` ko copy karke `.env` banao aur keys bharo:

```bash
cp .env.example .env
```

```env
LLM_API_KEY=your_key_here
LIVEKIT_URL=your_livekit_url
LIVEKIT_API_KEY=your_livekit_key
LIVEKIT_API_SECRET=your_livekit_secret
```

> ⚠️ `.env` ko kabhi GitHub par push mat karna.

### 4. PDF ingest karo (sirf pehli baar)

```bash
python -m langchain_agent.ingest
```

### 5. Server chalao

```bash
uvicorn backend.main:app --reload
```

Browser mein kholo: **http://localhost:8000**

---

## 💡 Example Questions

- What is MCP?
- MCP client aur server mein kya difference hai?
- MCP tools kaise discover aur invoke karte hain?

---

## 🔐 Safety

- **Input guardrails** — galat/harmful queries block
- **Output guardrails** — unsafe ya off-topic answers filter
- **PII handling** — personal data mask hota hai
- **Rate limiter** — abuse se bachne ke liye

---

## 🗺️ Roadmap

- [x] RAG over MCP course PDF
- [x] Voice input/output (STT + TTS)
- [x] Guardrails + rate limiting
- [ ] RAG evaluation (golden dataset, retriever metrics)
- [ ] Docker support
- [ ] Live demo deployment

---

## 👤 Author

**Madan Lal** — Agentic AI Engineer

- GitHub: [@madan164k](https://github.com/madan164k)
- LinkedIn: [madanlal-agenticai](https://linkedin.com/in/madanlal-agenticai/)



## 📄 License

MIT License
