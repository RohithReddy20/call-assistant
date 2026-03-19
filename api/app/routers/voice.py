"""Voice agent routes — WebRTC (browser) and Twilio WebSocket on the same server."""

from fastapi import APIRouter, BackgroundTasks, WebSocket

from pipecat.runner.types import SmallWebRTCRunnerArguments, WebSocketRunnerArguments
from pipecat.transports.smallwebrtc.connection import SmallWebRTCConnection
from pipecat.transports.smallwebrtc.request_handler import (
    SmallWebRTCPatchRequest,
    SmallWebRTCRequest,
    SmallWebRTCRequestHandler,
)

router = APIRouter()

_webrtc_handler = SmallWebRTCRequestHandler()


async def _run_bot(runner_args):
    """Import and run the bot (lazy to avoid circular imports)."""
    import sys, os

    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
    from bot import bot

    await bot(runner_args)


# ── WebRTC (browser simulation) ────────────────────────────────────

@router.post("/offer")
async def offer(request: SmallWebRTCRequest, background_tasks: BackgroundTasks):
    async def on_connection(connection: SmallWebRTCConnection):
        runner_args = SmallWebRTCRunnerArguments(webrtc_connection=connection)
        runner_args.handle_sigint = False
        background_tasks.add_task(_run_bot, runner_args)

    return await _webrtc_handler.handle_web_request(
        request=request,
        webrtc_connection_callback=on_connection,
    )


@router.patch("/offer")
async def ice_candidate(request: SmallWebRTCPatchRequest):
    await _webrtc_handler.handle_patch_request(request)
    return {"status": "success"}


# ── Twilio WebSocket ────────────────────────────────────────────────

@router.websocket("/ws")
async def twilio_websocket(websocket: WebSocket):
    await websocket.accept()
    runner_args = WebSocketRunnerArguments(websocket=websocket)
    runner_args.handle_sigint = False
    await _run_bot(runner_args)
