const faqTopics = [
  "How do I check my transfer's status?",
  "When will my money arrive?",
  "Why does it say my transfer's complete when the money hasn't arrived yet?",
  "Why is my transfer taking longer than the estimate?",
  "What is a proof of payment?",
  "What's a banking partner reference number?",
];

const setupSteps = [
  {
    title: "Install dependencies",
    command: "npm run install:voice",
  },
  {
    title: "Set up API keys in .env",
    detail: "GOOGLE_API_KEY, DEEPGRAM_API_KEY, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN",
  },
  {
    title: "Start ngrok tunnel",
    command: "ngrok http 7860",
  },
  {
    title: "Create TwiML Bin in Twilio Console",
    detail:
      'Use: <Response><Connect><Stream url="wss://YOUR_NGROK_URL/ws" /></Connect></Response>',
  },
  {
    title: "Assign TwiML Bin to your Twilio phone number",
    detail: 'Phone Numbers > Manage > Active Numbers > Set "A call comes in" to your TwiML Bin',
  },
  {
    title: "Start the voice agent",
    command: "npm run dev:voice",
  },
  {
    title: "Call your Twilio number!",
    detail: "The agent will greet you and answer FAQ questions",
  },
];

export default function Home() {
  return (
    <div className="min-h-screen bg-zinc-50 dark:bg-zinc-950 font-sans">
      <main className="max-w-3xl mx-auto py-16 px-6">
        {/* Header */}
        <div className="mb-12">
          <div className="inline-block px-3 py-1 mb-4 text-sm font-medium bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200 rounded-full">
            Voice AI Agent
          </div>
          <h1 className="text-4xl font-bold text-zinc-900 dark:text-zinc-50 mb-3">
            Wise Customer Support
          </h1>
          <p className="text-lg text-zinc-600 dark:text-zinc-400">
            AI-powered phone agent that handles &quot;Where is my money?&quot; inquiries from
            Wise&apos;s FAQ. Out-of-scope questions are deflected to a human agent.
          </p>
          <a
            href="/simulate"
            className="mt-4 inline-flex items-center gap-2 px-5 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-full transition-colors text-sm"
          >
            🎙 Try in Browser
          </a>
        </div>

        {/* Architecture */}
        <section className="mb-10">
          <h2 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50 mb-4">
            Architecture
          </h2>
          <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg p-6">
            <pre className="text-sm text-zinc-700 dark:text-zinc-300 overflow-x-auto whitespace-pre">
              {`Phone Call
   |
   v
Twilio (PSTN)
   |
   v
WebSocket (Media Streams)
   |
   v
Pipecat Pipeline
   |
   +-- Deepgram STT (Speech-to-Text)
   +-- Google Gemini (LLM with FAQ knowledge)
   +-- Deepgram TTS (Text-to-Speech)
   |
   v
Audio Response to Caller`}
            </pre>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            {["Pipecat", "Deepgram", "Google Gemini", "Twilio", "FastAPI"].map((tech) => (
              <span
                key={tech}
                className="px-3 py-1 text-sm bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 rounded-full"
              >
                {tech}
              </span>
            ))}
          </div>
        </section>

        {/* FAQ Topics */}
        <section className="mb-10">
          <h2 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50 mb-4">
            Supported FAQ Topics
          </h2>
          <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg divide-y divide-zinc-100 dark:divide-zinc-800">
            {faqTopics.map((topic, i) => (
              <div key={i} className="px-5 py-3 flex items-start gap-3">
                <span className="mt-0.5 flex-shrink-0 w-6 h-6 flex items-center justify-center bg-emerald-100 dark:bg-emerald-900 text-emerald-700 dark:text-emerald-300 rounded-full text-xs font-bold">
                  {i + 1}
                </span>
                <span className="text-zinc-700 dark:text-zinc-300">{topic}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-sm text-zinc-500 dark:text-zinc-500">
            Any question outside these topics triggers a polite handoff to a human agent, followed
            by call disconnection.
          </p>
        </section>

        {/* Setup */}
        <section className="mb-10">
          <h2 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50 mb-4">
            Setup Guide
          </h2>
          <div className="space-y-4">
            {setupSteps.map((step, i) => (
              <div
                key={i}
                className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg p-4"
              >
                <div className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-7 h-7 flex items-center justify-center bg-zinc-900 dark:bg-zinc-100 text-white dark:text-zinc-900 rounded-full text-sm font-bold">
                    {i + 1}
                  </span>
                  <div>
                    <p className="font-medium text-zinc-900 dark:text-zinc-50">{step.title}</p>
                    {step.command && (
                      <code className="mt-1 block text-sm bg-zinc-100 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 px-3 py-1.5 rounded">
                        {step.command}
                      </code>
                    )}
                    {step.detail && (
                      <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
                        {step.detail}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Key Behaviors */}
        <section>
          <h2 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50 mb-4">
            Agent Behavior
          </h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg p-5">
              <h3 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-2">In-scope</h3>
              <p className="text-sm text-zinc-600 dark:text-zinc-400">
                Answers questions from the &quot;Where is my money?&quot; FAQ section with
                empathetic, conversational responses optimized for voice.
              </p>
            </div>
            <div className="bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-lg p-5">
              <h3 className="font-semibold text-zinc-900 dark:text-zinc-50 mb-2">Out-of-scope</h3>
              <p className="text-sm text-zinc-600 dark:text-zinc-400">
                Politely explains the question is outside its expertise, informs the caller they
                will be transferred to a human agent, says goodbye, and disconnects the call.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
