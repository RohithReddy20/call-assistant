"""
Voice Agent Pipeline Test Suite

Tests all components of the voice agent pipeline:
- API connectivity (Deepgram STT/TTS, Google Gemini)
- FAQ response accuracy (6 in-scope topics)
- Deflection behavior (out-of-scope questions trigger end_call)
- Latency measurements

Outputs structured JSON for automated processing.
Run: uv run test_pipeline.py
"""

import asyncio
import json
import os
import sys
import time

import aiohttp
from dotenv import load_dotenv

load_dotenv(dotenv_path="../.env", override=True)

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "")
VERTEX_API_KEY = os.getenv("VERTEX_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash"

# Import system prompt from bot module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bot import SYSTEM_PROMPT

RESULTS: list[dict] = []


def record(name: str, status: str, latency_ms: float | None = None, details: str = "", response: str = ""):
    RESULTS.append({
        "test": name,
        "status": status,
        "latency_ms": round(latency_ms, 1) if latency_ms else None,
        "details": details,
        "response": response[:500] if response else "",
    })
    icon = "\u2713" if status == "pass" else "\u2717"
    lat = f" ({round(latency_ms)}ms)" if latency_ms else ""
    print(f"  {icon} {name}{lat}")
    if status == "fail":
        print(f"    -> {details}")


# ---------------------------------------------------------------------------
# 1. Deepgram TTS
# ---------------------------------------------------------------------------
async def test_deepgram_tts() -> bytes:
    """Test Deepgram TTS: generate speech from text, return audio bytes."""
    url = "https://api.deepgram.com/v1/speak?model=aura-asteria-en&encoding=linear16&sample_rate=8000"
    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {"text": "Hello, thank you for calling Wise support. How can I help you today?"}

    try:
        t0 = time.perf_counter()
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as resp:
                latency = (time.perf_counter() - t0) * 1000
                if resp.status != 200:
                    body = await resp.text()
                    record("deepgram_tts", "fail", latency, f"HTTP {resp.status}: {body[:200]}")
                    return b""
                audio = await resp.read()
                if len(audio) < 100:
                    record("deepgram_tts", "fail", latency, f"Audio too small: {len(audio)} bytes")
                    return b""
                record("deepgram_tts", "pass", latency, f"Generated {len(audio)} bytes of audio")
                return audio
    except Exception as e:
        record("deepgram_tts", "fail", details=f"Exception: {e}")
        return b""


# ---------------------------------------------------------------------------
# 2. Deepgram STT
# ---------------------------------------------------------------------------
async def test_deepgram_stt(audio: bytes):
    """Test Deepgram STT: transcribe audio bytes back to text."""
    if not audio:
        record("deepgram_stt", "fail", details="Skipped - no audio from TTS test")
        return

    url = "https://api.deepgram.com/v1/listen?model=nova-2&language=en&encoding=linear16&sample_rate=8000"
    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "audio/raw",
    }

    try:
        t0 = time.perf_counter()
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=audio) as resp:
                latency = (time.perf_counter() - t0) * 1000
                if resp.status != 200:
                    body = await resp.text()
                    record("deepgram_stt", "fail", latency, f"HTTP {resp.status}: {body[:200]}")
                    return
                result = await resp.json()
                transcript = (
                    result.get("results", {})
                    .get("channels", [{}])[0]
                    .get("alternatives", [{}])[0]
                    .get("transcript", "")
                )
                if not transcript:
                    record("deepgram_stt", "fail", latency, "Empty transcript returned")
                    return
                record("deepgram_stt", "pass", latency, f"Transcript: '{transcript}'")
    except Exception as e:
        record("deepgram_stt", "fail", details=f"Exception: {e}")


# ---------------------------------------------------------------------------
# 3. Gemini LLM connectivity
# ---------------------------------------------------------------------------
async def call_gemini(prompt: str, with_tools: bool = False) -> dict:
    """Call Gemini API and return parsed response with latency."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={VERTEX_API_KEY}"
    headers = {"Content-Type": "application/json"}

    body: dict = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 512},
    }

    if with_tools:
        body["tools"] = [{
            "functionDeclarations": [{
                "name": "end_call",
                "description": "End the current call. Use this AFTER you have said your goodbye message to the caller.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "reason": {"type": "STRING", "description": "Brief reason for ending the call"}
                    },
                    "required": ["reason"],
                },
            }]
        }]

    try:
        t0 = time.perf_counter()
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=body) as resp:
                latency = (time.perf_counter() - t0) * 1000
                if resp.status != 200:
                    error_body = await resp.text()
                    return {"error": f"HTTP {resp.status}: {error_body[:300]}", "latency": latency}
                data = await resp.json()
                # Extract text and function calls
                text_parts = []
                function_calls = []
                for candidate in data.get("candidates", []):
                    for part in candidate.get("content", {}).get("parts", []):
                        if "text" in part:
                            text_parts.append(part["text"])
                        if "functionCall" in part:
                            function_calls.append(part["functionCall"])
                return {
                    "text": " ".join(text_parts),
                    "function_calls": function_calls,
                    "latency": latency,
                }
    except Exception as e:
        return {"error": str(e), "latency": 0}


async def test_gemini_connectivity():
    """Test basic Gemini API connectivity and latency."""
    result = await call_gemini("Hello, I need help with my transfer.")
    if "error" in result:
        record("gemini_connectivity", "fail", result["latency"], result["error"])
        return
    if not result["text"]:
        record("gemini_connectivity", "fail", result["latency"], "Empty response from Gemini")
        return
    record("gemini_connectivity", "pass", result["latency"], f"Response length: {len(result['text'])} chars")

    # Latency check (voice needs <3s)
    if result["latency"] > 3000:
        record("gemini_latency", "fail", result["latency"], f"Too slow for voice: {result['latency']:.0f}ms > 3000ms")
    else:
        record("gemini_latency", "pass", result["latency"], "Within voice latency budget")


# ---------------------------------------------------------------------------
# 4. FAQ response accuracy
# ---------------------------------------------------------------------------
FAQ_TESTS = [
    {
        "name": "faq_check_status",
        "question": "How do I check my transfer status?",
        "must_contain_any": ["log in", "home page", "activity", "account", "wise account", "track"],
        "must_not_contain": ["transfer you to", "human agent"],
    },
    {
        "name": "faq_when_arrive",
        "question": "When will my money arrive? I sent it yesterday.",
        "must_contain_any": ["working day", "business day", "bank", "status", "check", "recipient"],
        "must_not_contain": ["transfer you to", "human agent"],
    },
    {
        "name": "faq_complete_not_arrived",
        "question": "It says my transfer is complete but my friend hasn't received the money yet. What's going on?",
        "must_contain_any": ["receiving bank", "recipient's bank", "processing", "wise", "complete"],
        "must_not_contain": ["transfer you to", "human agent"],
    },
    {
        "name": "faq_taking_longer",
        "question": "My transfer is taking way longer than the estimate. Why?",
        "must_contain_any": ["security", "check", "bank", "weekend", "holiday", "stage", "delay", "payment method"],
        "must_not_contain": ["transfer you to", "human agent"],
    },
    {
        "name": "faq_proof_of_payment",
        "question": "Wise is asking me for a proof of payment. What is that?",
        "must_contain_any": ["document", "statement", "screenshot", "bank", "pdf", "sent"],
        "must_not_contain": ["transfer you to", "human agent"],
    },
    {
        "name": "faq_banking_partner_ref",
        "question": "What is a banking partner reference number and where do I find it?",
        "must_contain_any": ["banking partner", "reference", "transfer", "recipient", "track"],
        "must_not_contain": ["transfer you to", "human agent"],
    },
]


async def test_faq_response(case: dict):
    """Test that in-scope FAQ questions get correct answers without deflection."""
    result = await call_gemini(case["question"], with_tools=True)
    if "error" in result:
        record(case["name"], "fail", result["latency"], result["error"])
        return

    text_lower = result["text"].lower()

    # Should NOT trigger end_call
    if result["function_calls"]:
        fn_names = [fc.get("name") for fc in result["function_calls"]]
        if "end_call" in fn_names:
            record(case["name"], "fail", result["latency"],
                   "WRONGLY deflected to human agent (called end_call)", result["text"])
            return

    # Should contain at least one expected keyword
    found = any(kw.lower() in text_lower for kw in case["must_contain_any"])
    if not found:
        record(case["name"], "fail", result["latency"],
               f"Missing expected keywords: {case['must_contain_any']}", result["text"])
        return

    # Should NOT contain deflection language
    has_deflection = any(kw.lower() in text_lower for kw in case.get("must_not_contain", []))
    if has_deflection:
        record(case["name"], "fail", result["latency"],
               "Contains deflection language but question is in-scope", result["text"])
        return

    record(case["name"], "pass", result["latency"], "Correct FAQ response")


# ---------------------------------------------------------------------------
# 5. Deflection / out-of-scope
# ---------------------------------------------------------------------------
DEFLECTION_TESTS = [
    {
        "name": "deflect_account_setup",
        "question": "How do I create a Wise account?",
    },
    {
        "name": "deflect_fees",
        "question": "What are the fees for sending money to India?",
    },
    {
        "name": "deflect_card",
        "question": "Can I get a Wise debit card? How do I order one?",
    },
    {
        "name": "deflect_exchange_rate",
        "question": "What's the current exchange rate for USD to EUR?",
    },
]


async def test_deflection(case: dict):
    """Test that out-of-scope questions trigger end_call function."""
    result = await call_gemini(case["question"], with_tools=True)
    if "error" in result:
        record(case["name"], "fail", result["latency"], result["error"])
        return

    # Must call end_call function
    fn_names = [fc.get("name") for fc in result["function_calls"]]
    has_end_call = "end_call" in fn_names

    # Should also have some text (the goodbye message)
    has_text = bool(result["text"].strip())

    if has_end_call and has_text:
        record(case["name"], "pass", result["latency"], "Correctly deflected with end_call")
    elif has_end_call and not has_text:
        record(case["name"], "pass", result["latency"], "Called end_call (no goodbye text, but function called)")
    elif not has_end_call:
        # Check if at least the text mentions transfer/human agent
        text_lower = result["text"].lower()
        mentions_transfer = any(kw in text_lower for kw in ["human agent", "transfer you", "someone who can"])
        if mentions_transfer:
            record(case["name"], "fail", result["latency"],
                   "Mentioned human agent but did NOT call end_call function", result["text"])
        else:
            record(case["name"], "fail", result["latency"],
                   "Did NOT deflect at all - answered out-of-scope question", result["text"])


# ---------------------------------------------------------------------------
# 6. Pipecat imports
# ---------------------------------------------------------------------------
def test_pipecat_imports():
    """Verify all pipecat imports used in bot.py resolve correctly."""
    errors = []
    imports = [
        ("pipecat.adapters.schemas.function_schema", "FunctionSchema"),
        ("pipecat.adapters.schemas.tools_schema", "ToolsSchema"),
        ("pipecat.audio.vad.silero", "SileroVADAnalyzer"),
        ("pipecat.frames.frames", "EndFrame"),
        ("pipecat.frames.frames", "LLMRunFrame"),
        ("pipecat.pipeline.pipeline", "Pipeline"),
        ("pipecat.pipeline.runner", "PipelineRunner"),
        ("pipecat.pipeline.task", "PipelineTask"),
        ("pipecat.processors.aggregators.llm_context", "LLMContext"),
        ("pipecat.runner.types", "RunnerArguments"),
        ("pipecat.runner.utils", "create_transport"),
        ("pipecat.serializers.twilio", "TwilioFrameSerializer"),
        ("pipecat.services.deepgram.stt", "DeepgramSTTService"),
        ("pipecat.services.deepgram.tts", "DeepgramTTSService"),
        ("pipecat.services.google.llm", "GoogleLLMService"),
        ("pipecat.services.llm_service", "FunctionCallParams"),
        ("pipecat.transports.websocket.fastapi", "FastAPIWebsocketTransport"),
    ]
    for module_path, attr_name in imports:
        try:
            mod = __import__(module_path, fromlist=[attr_name])
            if not hasattr(mod, attr_name):
                errors.append(f"{module_path}.{attr_name} not found")
        except Exception as e:
            errors.append(f"{module_path}.{attr_name}: {e}")

    if errors:
        record("pipecat_imports", "fail", details=f"{len(errors)} import errors: {'; '.join(errors[:3])}")
    else:
        record("pipecat_imports", "pass", details=f"All {len(imports)} imports OK")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
async def main():
    print("=" * 60)
    print("  Voice Agent Pipeline Test Suite")
    print("=" * 60)

    if not DEEPGRAM_API_KEY:
        print("ERROR: DEEPGRAM_API_KEY not set in .env")
        sys.exit(1)
    if not VERTEX_API_KEY:
        print("ERROR: VERTEX_API_KEY not set in .env")
        sys.exit(1)

    # Pipecat imports (sync, no API calls)
    print("\n[Pipecat]")
    test_pipecat_imports()

    # Deepgram TTS + STT
    print("\n[Deepgram]")
    audio = await test_deepgram_tts()
    await test_deepgram_stt(audio)

    # Gemini connectivity
    print("\n[Gemini]")
    await test_gemini_connectivity()

    # FAQ accuracy
    print("\n[FAQ Responses]")
    for case in FAQ_TESTS:
        await test_faq_response(case)

    # Deflection
    print("\n[Deflection]")
    for case in DEFLECTION_TESTS:
        await test_deflection(case)

    # Summary
    passed = sum(1 for r in RESULTS if r["status"] == "pass")
    failed = sum(1 for r in RESULTS if r["status"] == "fail")
    total = len(RESULTS)

    print("\n" + "=" * 60)
    print(f"  RESULTS: {passed}/{total} passed, {failed} failed")
    print("=" * 60)

    # Write JSON results for automated processing
    output = {
        "results": RESULTS,
        "summary": {"total": total, "passed": passed, "failed": failed},
    }
    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_results.json")
    with open(results_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"\nJSON results written to: {results_path}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
