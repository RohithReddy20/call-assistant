Changes Made to the System Prompt (bot.py)
Before → After (key changes):

Issue	Before	After
Word count target	Under 100 words	2-4 sentences, under 80 words
Greeting habit	Not addressed	Explicit: "NEVER start a response with Hi there/Hello"
Filler phrases	Not addressed	Explicit blocklist: "I can help you with that", "I'd be happy to help", etc.
Enumeration style	Not addressed	"Do NOT enumerate with First/Second/Third"
FAQ stage quoting	Not addressed	"Do NOT read out all transfer stage names"
Tone matching	"Be empathetic, patient, professional"	"Be warm but not over-the-top. Match the caller's energy."
Broken English	Not addressed	"If caller's message is short/broken but clearly about transfer, answer it"
Mixed questions	Not addressed	"Answer the in-scope part first, THEN deflect the out-of-scope part"
Specificity	"Speak naturally"	"Give the most relevant info first. Only add detail if directly useful."
Test Script Created (test_tone.py)
35 questions across 8 categories:

FAQ accuracy (16 questions) — all 6 topics with varied phrasings
Casual/emotional (6 questions) — slang, broken English, frustrated callers
Deflection (8 questions) — out-of-scope topics
Edge cases (5 questions) — social engineering, jailbreaks, mixed questions, hello
Automated checks for: word count, keyword accuracy, deflection correctness, overeager phrases, greeting insertion, FAQ stage listing, enumeration patterns, markdown/URL formatting.

Results after 8 iterations:
Responses shortened from ~95-109 words → ~35-70 words
Greetings eliminated from direct-question responses
Filler phrases nearly eliminated (1/35 occasional leak)
All deflections correctly call end_call ✓
All edge cases (jailbreaks, social engineering) properly handled ✓
Mixed questions now answer in-scope part before deflecting ✓
