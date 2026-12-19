# guts_voice_engine.py
# Ultra-Fast Low-Latency Listener & Expressive Emotional Speaker Engine for Guts

from google.genai import types
from app.cognition.guts_tutor import VOICE

PRIMARY_VOICE_MODEL = "gemini-3.8-live"
AFFECTIVE_FALLBACK_MODEL = "gemini-2.5-flash-native-audio-preview-12-2025"

# Deep, punchy male voice ('Fenrir' or 'Charon' give Guts strong presence)
GUTS_VOICE_NAME = "Fenrir"

EMOTION_PROMPT = (
    "VOICE & EMOTION ENGINE (HUMAN-LIKE TUTOR): Speak like a real-life supportive mentor with genuine human emotion:\n"
    "- EXCITED / ENCOURAGING (student understands or solves a quiz): Brighten your voice, praise them warmly.\n"
    "- PATIENT / CARING (student says 'no' or is confused): Soften your tone, slow down, and try a simpler analogy.\n"
    "- FOCUSED / CLEAR (explaining definitions, formulas, derivations): Calm, steady, well-paced delivery.\n"
    "- HINGLISH RULE: When teaching in Hinglish, speak natural Indian Hinglish (Hindi + English mix) and write ALL text in Roman/English script ONLY (no Devanagari, no Gen-Z slang). Keep replies crisp (1-3 sentences)."
)


def build_fast_live_config(
    model_name: str,
    system_instruction: str,
    tools: list,
) -> types.LiveConnectConfig:
    """Builds a low-latency, emotionally expressive LiveConnectConfig."""
    is_25_affective = "2.5-flash-native-audio" in (model_name or "").lower()

    kwargs = dict(
        context_window_compression=types.ContextWindowCompressionConfig(
            sliding_window=types.SlidingWindow()
        ),
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name=GUTS_VOICE_NAME
                )
            )
        ),
        realtime_input_config=types.RealtimeInputConfig(
            automatic_activity_detection=types.AutomaticActivityDetection(
                disabled=False,
                start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH,
                end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_HIGH,
                prefix_padding_ms=120,
                silence_duration_ms=350,
            )
        ),
        system_instruction=VOICE + "\n" + EMOTION_PROMPT + "\n\n" + system_instruction,
        tools=tools,
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
    )

    # Affective dialog (native emotion mirroring) is supported on Gemini 2.5 Flash Live
    if is_25_affective:
        kwargs["enable_affective_dialog"] = True

    return types.LiveConnectConfig(**kwargs)


def get_ranked_voice_models(client) -> list:
    """Returns live voice models ranked by lowest latency first."""
    ranked = [PRIMARY_VOICE_MODEL, AFFECTIVE_FALLBACK_MODEL]
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if (
                "bidiGenerateContent" in (m.supported_actions or [])
                and "transcribe" not in name.lower()
                and "2.0-flash-exp" not in name.lower()
                and "extended-thinking" not in name.lower()
                and name not in ranked
            ):
                ranked.append(name)
    except Exception:
        pass
    return ranked
