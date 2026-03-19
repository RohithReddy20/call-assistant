# Wise Voice Agent API

AI-powered customer support voice agent for Wise, handling "Where is my money?" FAQs over phone (Twilio) and browser (WebRTC).

## Architecture

```
Caller ──► Twilio / WebRTC ──► FastAPI ──► Pipecat Pipeline
                                            │
                                    Deepgram STT (speech → text)
                                            │
                                    Google Gemini 2.5 Flash (LLM)
                                            │
                                    Deepgram TTS (text → speech)
                                            │
                                          Caller
```

- **STT:** Deepgram
- **LLM:** Google Gemini 2.5 Flash (temperature 0.3)
- **TTS:** Deepgram (voice: aura-asteria-en)
- **Orchestration:** [Pipecat](https://github.com/pipecat-ai/pipecat)
- **Transport:** Twilio WebSocket (phone) / SmallWebRTC (browser)

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- API keys for Deepgram, Google Vertex AI, and Twilio (for phone calls)

## Setup

```bash
cd api
cp ../.env.example ../.env   # fill in your API keys
uv sync
```

## Running

```bash
# Development server
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Or via main.py
uv run python main.py
```

### Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| POST | `/voice/offer` | WebRTC offer (browser) |
| PATCH | `/voice/offer` | WebRTC ICE candidate |
| WS | `/voice/ws` | Twilio WebSocket |

### Twilio Setup

Point your Twilio phone number's webhook to your server's TwiML endpoint. For local development, use ngrok to expose port 8000.

## Testing

```bash
# Pipeline tests — API connectivity, FAQ accuracy, deflection, latency
uv run python test_pipeline.py

# Tone tests — voice-readiness, filler phrase avoidance, brevity
uv run python test_tone.py
```

Results are written to `test_results.json` and `test_tone_results.json`.

## Project Structure

```
api/
├── bot.py              # Pipecat pipeline: system prompt, STT/LLM/TTS wiring, tool handling
├── main.py             # Uvicorn entry point
├── app/
│   ├── main.py         # FastAPI app, CORS, router registration
│   └── routers/
│       └── voice.py    # WebRTC + Twilio WebSocket routes
├── test_pipeline.py    # Pipeline integration tests
└── test_tone.py        # Tone and voice-readiness tests
```
