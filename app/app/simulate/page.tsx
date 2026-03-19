"use client";

import { useState, useRef, useCallback, useEffect } from "react";

const BOT_URL = process.env.NEXT_PUBLIC_BOT_URL || "http://localhost:8000";

type Status = "idle" | "connecting" | "connected" | "error";

export default function SimulatePage() {
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string | null>(null);
  const [isMuted, setIsMuted] = useState(false);
  const pcRef = useRef<RTCPeerConnection | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const cleanup = useCallback(() => {
    if (pcRef.current) {
      pcRef.current.close();
      pcRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
  }, []);

  useEffect(() => {
    return cleanup;
  }, [cleanup]);

  const connect = useCallback(async () => {
    setStatus("connecting");
    setError(null);
    cleanup();

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const pc = new RTCPeerConnection();
      pcRef.current = pc;

      // Data channel required by pipecat for signaling
      pc.createDataChannel("chat");

      // Pipecat expects 3 transceivers: audio (sendrecv), video, screenVideo (recvonly)
      const audioTransceiver = pc.addTransceiver("audio", { direction: "sendrecv" });
      audioTransceiver.sender.replaceTrack(stream.getAudioTracks()[0]);
      pc.addTransceiver("video", { direction: "recvonly" });
      pc.addTransceiver("video", { direction: "recvonly" });

      // Play remote audio
      pc.ontrack = (event) => {
        if (event.track.kind === "audio" && audioRef.current) {
          const remoteStream = new MediaStream([event.track]);
          audioRef.current.srcObject = remoteStream;
          audioRef.current.play().catch(() => {});
        }
      };

      pc.onconnectionstatechange = () => {
        if (pc.connectionState === "connected") {
          setStatus("connected");
        } else if (
          pc.connectionState === "failed" ||
          pc.connectionState === "disconnected"
        ) {
          setStatus("error");
          setError("Connection lost");
        }
      };

      // Create offer and send to bot
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);

      const resp = await fetch(`${BOT_URL}/voice/offer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sdp: offer.sdp,
          type: offer.type,
        }),
      });

      if (!resp.ok) {
        throw new Error(`Bot server returned ${resp.status}`);
      }

      const answer = await resp.json();
      await pc.setRemoteDescription(
        new RTCSessionDescription({ sdp: answer.sdp, type: answer.type })
      );
    } catch (err) {
      setStatus("error");
      setError(err instanceof Error ? err.message : "Failed to connect");
    }
  }, [cleanup]);

  const disconnect = useCallback(() => {
    cleanup();
    setStatus("idle");
    setIsMuted(false);
  }, [cleanup]);

  const toggleMute = useCallback(() => {
    if (streamRef.current) {
      const audioTrack = streamRef.current.getAudioTracks()[0];
      if (audioTrack) {
        audioTrack.enabled = !audioTrack.enabled;
        setIsMuted(!audioTrack.enabled);
      }
    }
  }, []);

  return (
    <div className="min-h-screen bg-zinc-50 dark:bg-zinc-950 font-sans">
      <main className="max-w-xl mx-auto py-16 px-6">
        {/* Header */}
        <div className="mb-8">
          <a
            href="/"
            className="text-sm text-zinc-500 hover:text-zinc-700 dark:hover:text-zinc-300 mb-4 inline-block"
          >
            ← Back
          </a>
          <div className="inline-block ml-3 px-3 py-1 mb-4 text-sm font-medium bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 rounded-full">
            Browser Simulation
          </div>
          <h1 className="text-3xl font-bold text-zinc-900 dark:text-zinc-50 mb-2">
            Talk to the Agent
          </h1>
          <p className="text-zinc-600 dark:text-zinc-400">
            Speak directly to the Wise support agent from your browser — no
            Twilio or phone call required.
          </p>
        </div>

        {/* Prerequisites */}
        <div className="mb-6 bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-800 rounded-lg p-4">
          <p className="text-sm text-amber-800 dark:text-amber-200">
            Make sure{" "}
            <code className="bg-amber-100 dark:bg-amber-900 px-1.5 py-0.5 rounded text-xs">
              npm run dev
            </code>{" "}
            is running — the voice agent is served from the same API server.
          </p>
        </div>

        {/* Call UI */}
        <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl p-8 text-center">
          {/* Status indicator */}
          <div className="mb-6">
            <div
              className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium ${
                status === "connected"
                  ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200"
                  : status === "connecting"
                    ? "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200"
                    : status === "error"
                      ? "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200"
                      : "bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400"
              }`}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  status === "connected"
                    ? "bg-emerald-500 animate-pulse"
                    : status === "connecting"
                      ? "bg-yellow-500 animate-pulse"
                      : status === "error"
                        ? "bg-red-500"
                        : "bg-zinc-400"
                }`}
              />
              {status === "idle" && "Ready"}
              {status === "connecting" && "Connecting…"}
              {status === "connected" && "Connected — speak now"}
              {status === "error" && "Disconnected"}
            </div>
          </div>

          {error && (
            <p className="mb-4 text-sm text-red-600 dark:text-red-400">
              {error}
            </p>
          )}

          {/* Controls */}
          <div className="flex items-center justify-center gap-4">
            {status === "idle" || status === "error" ? (
              <button
                onClick={connect}
                className="px-6 py-3 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-full transition-colors cursor-pointer"
              >
                Start Call
              </button>
            ) : status === "connecting" ? (
              <button
                disabled
                className="px-6 py-3 bg-yellow-600 text-white font-medium rounded-full opacity-75 cursor-not-allowed"
              >
                Connecting…
              </button>
            ) : (
              <>
                <button
                  onClick={toggleMute}
                  className={`px-5 py-3 font-medium rounded-full transition-colors cursor-pointer ${
                    isMuted
                      ? "bg-zinc-200 dark:bg-zinc-700 text-zinc-700 dark:text-zinc-300"
                      : "bg-zinc-100 dark:bg-zinc-800 text-zinc-900 dark:text-zinc-100"
                  }`}
                >
                  {isMuted ? "Unmute" : "Mute"}
                </button>
                <button
                  onClick={disconnect}
                  className="px-6 py-3 bg-red-600 hover:bg-red-700 text-white font-medium rounded-full transition-colors cursor-pointer"
                >
                  End Call
                </button>
              </>
            )}
          </div>
        </div>

        {/* Hidden audio element for playback */}
        <audio ref={audioRef} autoPlay playsInline />
      </main>
    </div>
  );
}
