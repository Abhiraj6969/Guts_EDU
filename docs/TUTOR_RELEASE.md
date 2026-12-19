# GUTS Tutor for Windows | 18 December 2026

## Open the updated classroom

Launch [dist/GUTS Tutor/GUTS Tutor.exe](../dist/GUTS%20Tutor/GUTS%20Tutor.exe). Keep its _internal folder alongside it. The older root executable and Tutor source launcher remain intact. The new folder includes Python, Qt and Piper voices. Ollama and the model caches are shared with this PC. A new computer still needs those dependencies. This is a Windows folder build tested on this laptop.

Use Detailed mode. Enter a topic and optionally put “8 sections with examples” in Instructions. Choose English, Hindi or Hinglish independently for teaching and notes. Overview targets 2–4 concepts. Detailed usually targets 3–10, or 2–5 for ten minutes or less. Explicit requests for 2–12 sections apply to generated topics. Existing reference courses and specialized math lessons have their own structure. A length or validation failure may still require a narrower request.

## Why the pages looked repetitive

The local schema capped drafts at six notes, the prompt asked for four to six, and the converter attached the worked solution and mistake only to page one. Source excerpts also stopped at six. The new classroom adapts the supplied notes-generator.zip teaching structure, depth controls, keyword highlighting, practice and HTML export to Qt. It uses local schema-constrained generation, chapter revision links and local diagrams. The Node service, remote image search and external keys are unused. [Google’s API terms](https://ai.google.dev/gemini-api/terms) restrict use to adults and exclude apps likely to be accessed by minors.

Generated pages carry a heading, definition, explanation, concrete example, misconception, practice question and separate spoken script. An unfinished matching roadmap gets one targeted continuation. Blank fields, exact repeats and mismatched continuations are checked. Structural validation cannot establish factual accuracy or catch all paraphrases.

## Results

- [248 tests passed](test-runs/notes-final.xml) in 31.07 seconds. The fitz import produced a deprecation warning. [Packaged diagnostic](test-runs/tutor-check.json) exited successfully with Create enabled, physical microphone off, three synthesized WAVs and an English recording transcribed correctly. The packaged archive also contained the new continuation, science corrections and speech model selection.
- [Eight-section water cycle](test-runs/notes-desktop/lesson.html) took [46.77 seconds](test-runs/notes-separated/timing.json) for the recorded model request including 21.91 seconds to first token during competing work. Replaying that draft through the updated checks corrected several generated errors including sublimation. [Seventh page](test-runs/notes-desktop/page-7.png) and [classroom](test-runs/notes-desktop/teaching.png) are desktop captures.
- [Ten-section plate tectonics](test-runs/notes-plates-final/checked.html) took [37.66 seconds](test-runs/notes-plates-final/timing.json) for both model requests. The first returned only three of ten planned sections. The second supplied the remaining seven. Replay with science corrections replaced a mistaken ridge-length calculation with illustrative separation of 60 cm in 20 years. The lithosphere correction follows [USGS and Smithsonian](https://volcanoes.usgs.gov/about/edu/dynamicplanet/). These corrections address specific topics. Other claims still need review.
- Qwen3 4B ran across CPU and GPU and hit the 120-second section timeout. Qwen3 1.7B stayed on the GPU and remains the default. The installed Qwen3.5 4B was left alone. No additional LLM was downloaded. The generation runs used different prompts as the system was refined and do not establish a universal model ranking.
- A combined bilingual generation attempt produced unreliable Hindi in English notes. Academic writing and narration now run separately. The tested water-cycle examples have authored multilingual speech. On other topics local translation may fail, in which case Hinglish can use Hindi guidance and the original English example. Recall questions may remain in the notes language. Human naturalness, physical microphone performance, long lessons and arbitrary-subject quality remain unverified.

## Voice and storage

[English](test-runs/notes-desktop/english.wav) · [Hindi](test-runs/notes-desktop/hindi.wav) · [Hinglish](test-runs/notes-desktop/hinglish.wav)

Whisper Base rejected both Hindi and mixed samples. The app now tries installed Small for these languages and falls back to Base if missing. Explicit local model overrides take precedence. The [automatic replay](test-runs/notes-desktop/asr-auto.json) took 3.08 seconds for English, 7.67 for Hindi and 13.85 for Hinglish on these clips. Both non-English transcripts have word errors. Check the editable transcript before sending. Playback uses local voices and does not reproduce the native cloud voice.

The [measured footprint](test-runs/tutor-size.json) was 7,890,523,121 bytes including the 1.39 GB package, Ollama runtime, Qwen3 1.7B, BGE-M3 and both new Whisper caches. Development tools, generated files, existing unrelated models and future student data are outside this measurement. The full shared Ollama model directory alone occupies 16.37 GB. No models were deleted. No .env file was present in the package.

## Engineering handoff

Use scripts/build_tutor.ps1 from a fresh output directory for a full build. The current release also used build/refresh-tutor.spec to refresh the Python code after dependency analysis. Run the executable with --check-tutor in a writable test folder. Use the project Python modules benchmarks.notes_replay, benchmarks.notes_desktop and benchmarks.tutor_size for recorded-draft checks, desktop capture and storage accounting. Raw drafts in test-runs are debugging evidence. Use the checked HTML links above for study.

Next, evaluate unseen Hindi and Hinglish utterances and compare latency and technical-term errors. Test new subjects against independent answer keys and verify the Windows build on a clean machine with offline dependencies installed. See [development state](DEVELOPMENT_STATE.json) for the source manifest.
