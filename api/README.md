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

## Design Decisions

**Why hosted providers (Deepgram, Gemini) instead of open-source models?** This is a simple voice agent and I have limited experience running open-source inference at low latency. Hosted APIs let me focus on the agent behavior rather than infrastructure. In production I'd evaluate open-source alternatives (Whisper, Coqui, etc.) for cost and latency tradeoffs.

**Why is the FAQ content in the system prompt instead of RAG?** The knowledge base is small — 6 FAQ topics from one page. Embedding it directly in the prompt is simpler, faster (no retrieval latency), and perfectly adequate at this scale. For a production system with thousands of documents, I'd use a RAG pipeline with vector search.

**How were the prompts developed?** I ran an iterative test loop using a code agent:

1. Wrote `test_tone.py` with 35 questions across 8 categories (FAQ accuracy, casual/emotional, deflection, edge cases)
2. Ran tests, identified failure patterns, refined the system prompt
3. Repeated for 8 iterations

Key improvements through the loop:

| Issue | Before | After |
|-------|--------|-------|
| Word count | Under 100 words | 2–4 sentences, under 80 words |
| Greeting habit | Not addressed | "NEVER start with Hi there/Hello" |
| Filler phrases | Not addressed | Explicit blocklist |
| Enumeration style | Not addressed | "Do NOT enumerate with First/Second/Third" |
| FAQ stage quoting | Not addressed | "Do NOT read out all transfer stage names" |
| Tone matching | "Be empathetic, patient, professional" | "Be warm but not over-the-top. Match the caller's energy." |
| Broken English | Not addressed | "If message is short/broken but clearly about transfer, answer it" |
| Mixed questions | Not addressed | "Answer in-scope part first, THEN deflect" |

Results: responses shortened from ~95–109 words to ~35–70 words, filler phrases nearly eliminated (1/35 occasional leak), all deflections and edge cases (jailbreaks, social engineering) handled correctly.

## Known Limitations

- **Twilio phone testing:** Calls weren't connecting reliably during development, so I didn't spend much time debugging the Twilio path. The browser simulation (WebRTC) is the intended way to demo and test the full voice loop end-to-end.
- **No warm transfer:** `end_call` disconnects the call rather than dialing a human agent. In production this would hand off to a contact center via SIP or Twilio's `<Dial>`.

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
