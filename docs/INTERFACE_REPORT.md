# GUTS EDU desktop redesign

19 December 2026 · Iteration 30

The new classroom uses warm paper backgrounds, berry actions, peach illustration, mint learning cues and lilac conversation panels. The book, plant, cup and pencil are original SVG artwork rendered locally. The [EduVista dashboard](https://dribbble.com/shots/27761874-EduVista-Modern-Education-Dashboard-UI) informed the pastel grouping and [Microsoft’s Windows UI guidance](https://learn.microsoft.com/en-us/windows/apps/develop/user-interface) informed the navigation and motion.

## Screens

[Plan](test-runs/paper/setup.png) · [Laptop](test-runs/paper/laptop.png) · [Narrow window](test-runs/paper/compact.png) · [Smart Notes](test-runs/paper/notes.png) · [Teaching](test-runs/paper/lesson.png) · [Report](test-runs/paper/report.png) · [Studio](test-runs/paper/studio/setup.png)

- The top bar shows the current step. Animated sparkles pause while the setup screen is hidden or inactive. Turn off Motion to disable them and the 210 ms transitions. The app saves this preference locally. Studio skips fades around the graphics surface.
- The two setup cards stack below 990 pixels. Preparation stays accessible while the form scrolls. The first preview exposed a 1,296-pixel minimum width because the hidden lesson screen reserved space for all actions simultaneously. Initializing the generation controls before showing the window resolved that issue.
- Notes, tables, worked examples and diagrams share the light palette. The teaching screen gives the acknowledgement action more emphasis. The report shows elapsed study time, acknowledged topics and quiz results above the detailed log.

## Reproduction

Run `python -m benchmarks.paper_preview` from the project root using the project environment. Set `GUTS_STUDIO=1` for the second variant. Both completed the temporary-profile walkthrough at 1180×850, 800×680 and 1024×720 for setup and 1180×850 for the remaining screens. The walkthrough uses a five-page local machine-learning fixture, simulates a 1/2 quiz result after capturing the report and verifies the score refresh. The very short study time in the preview reflects automation. Speech playback and external alerts are stubbed.

The release build uses `GUTS_EDU.spec` for a clean dependency analysis. For this UI-only rebuild, `scripts/refresh_paper.spec` reuses the existing local dependency list, adds ui.paper and recompiles Python sources. Run the executable with `--check-interface` in a writable test directory to capture a temporary profile as interface-check.png.

## Remaining validation

Inspect at 125% and 150% Windows scaling on physical displays and check keyboard-only operation with long lesson titles. The sample Hinglish lesson displays some Devanagari in the transcript. Check the curated ML narration separately before changing the voice input. Live generation speed, microphone accuracy, audio quality, guardian delivery and clean-machine installation remain outside this walkthrough.


## Release evidence

[Full suite](test-runs/paper/tests.xml) passed all 256 tests in 81.66 s with a fitz deprecation warning. The [packaged setup](test-runs/paper/interface-check.png) rendered offscreen with exit code 0. Each of `GUTS EDU.exe`, `GUTS EDU Tutor.exe`, `dist/GUTS_EDU.exe` is 484,612,507 bytes. SHA-256 is `F7A62F9B7B0E2D36985666BA38BF26951474BD0E0C9AFAF7F18D87C517471533`. The previous executable is in build/previous-ui.exe.
