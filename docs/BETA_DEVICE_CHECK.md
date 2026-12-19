# Local beta check

Use a disposable student profile with local voice selected. Leave screen sharing, camera and report delivery off. Do not record a person without their informed permission. You can run this check without saving audio. Keep any voluntary recordings separate from the repository and diagnostic archives.

## Before a lesson

1. Launch the app. Confirm the microphone starts off and its meter does not move when you speak. Enable the mic intentionally. Check the meter and transcript. Disable it and confirm further speech produces no transcript.
2. Run the speaker check. Verify sound at normal volume. Mute during speech and listen for queued words. Unmute and check that only the new response plays.
3. Repeat each language test twice with the intended language selected. Write down the intended terms before speaking. Include one new topic and one negative request. A clarification counts separately from a correct request.

| Mode | Example request | What to check |
|---|---|---|
| English | Teach me how a database index works. | The lesson covers database indexing. |
| Hindi | मुझे प्रकाश का परावर्तन सीखना है। | Check the transcript and the spoken explanation in Hindi. |
| Hinglish | Mujhe economics basic se seekhna hai. | The subject survives without substitution. |
| Technical | TCP aur UDP mein kya farak hai? | Both acronyms and the comparison survive. |
| Negative | Mujhe abhi naya lesson nahi chahiye. | No new lesson starts. |

## While teaching

1. Ask for a first lesson on AI. Wait for a readable module and confirm teaching begins after the notes-ready announcement.
2. Interrupt mid-sentence. Ask why the example works. Record how quickly playback stops and whether the previous response restarts unexpectedly.
3. Ask for another example, refer to a number in it and ask to resume. Check the answer uses the same quantities and that the correct teaching line resumes.
4. Edit a note, change topics and return to the previous lesson. Verify text, cursor in the lesson and assessment state. Close normally and reopen the local report.
5. Repeat interruption once with a headset and once on speakers. Stay silent during a reply and check that the app never answers itself. If echo occurs, mute the mic and use typed input.

## Record observations locally

For each trial log device, language setting, distance, noise, intended words, observed words, action, first meaningful text, first audible sound, stopping delay and any duplicated speech. Mark unobserved items unknown. Report the number of attempts, correct intents, retained keywords, wrong actions and clarifications per language. Do not include real names or account secrets.

## Independent grading

A separate reviewer should create and label unseen responses without consulting tutor decisions. Use a UTF-8 tab-separated file with the columns skill, classification and response. Run python -m benchmarks.v52_accuracy --evaluation PATH with the held-out file path. Keep the evaluation file separate from development fixtures. Freeze its hash before running the grader. Review false full credit and disagreements with a second human. The existing 110 development cases remain development evidence.
