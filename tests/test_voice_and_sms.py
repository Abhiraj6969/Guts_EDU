import io
import wave
from unittest.mock import Mock

import httpx
import numpy as np

from audio.microphone import MicrophoneStream
from core.config import AppConfig
from focus.progress_report import StudySummaryReport, send_parent_sms
from storage.database import Database
from storage.learning_profile import LearningProfileStore


def test_automatic_and_manual_voice_capture(monkeypatch):
    stream = Mock()
    factory = Mock(return_value=stream)
    monkeypatch.setattr("audio.microphone.sd.InputStream", factory)
    mic = MicrophoneStream()
    phrases = []
    mic.on_speech_phrase = phrases.append
    assert mic.start()
    callback = factory.call_args.kwargs["callback"]
    speech = np.full((800, 1), 0.05, dtype="float32")
    silence = np.zeros_like(speech)
    for block in [speech] * 10 + [silence] * 9:
        callback(block, 800, None, None)
    assert len(phrases) == 1
    mic.begin_manual_phrase()
    for block in [speech] * 10 + [silence] * 9:
        callback(block, 800, None, None)
    with wave.open(io.BytesIO(mic.finish_manual_phrase())) as wav:
        assert wav.getnframes() == 19 * 800
        assert wav.getframerate() == 16000
    assert len(phrases) == 1
    mic.suppress_capture = lambda: True
    for block in [speech] * 10 + [silence] * 9:
        callback(block, 800, None, None)
    assert len(phrases) == 1


def test_parent_phone_persistence_and_sms_submission(tmp_path, monkeypatch):
    store = LearningProfileStore(Database(tmp_path / "test.db"))
    profile = store.get_profile()
    profile.parent_phone = "+12025550123"
    store.save_profile(profile)
    assert store.get_profile().parent_phone == profile.parent_phone
    config = AppConfig(data_dir=tmp_path, twilio_account_sid="AC" + "0" * 32,
                       twilio_auth_token="test", twilio_from_number="+12025550124")
    report = StudySummaryReport("Student", 30, 12, [], None, 0, True, "")
    post = Mock(return_value=httpx.Response(201, request=httpx.Request("POST", "https://api.twilio.com"),
                                           json={"sid": "SM123", "status": "queued"}))
    monkeypatch.setattr("focus.progress_report.httpx.post", post)
    assert not send_parent_sms(report, config, "123")[0]
    post.assert_not_called()
    ok, message = send_parent_sms(report, config, profile.parent_phone)
    assert ok and "queued" in message
    assert post.call_args.kwargs["data"]["To"] == profile.parent_phone
    assert "ended the study session early" in post.call_args.kwargs["data"]["Body"]
    post.side_effect = httpx.ConnectTimeout("timeout")
    assert not send_parent_sms(report, config, profile.parent_phone)[0]


def test_voice_interrupt_preserves_start_of_question(monkeypatch):
    factory = Mock()
    monkeypatch.setattr("audio.microphone.sd.InputStream", factory)
    mic = MicrophoneStream()
    speaking = [True]
    def interrupt():
        speaking[0] = False
    mic.suppress_capture = lambda: speaking[0]
    mic.on_interrupt = interrupt
    captured = []
    mic.on_speech_phrase = captured.append
    assert mic.start()
    cb = factory.call_args.kwargs["callback"]
    question = np.full((800, 1), 0.12, dtype="float32")
    for block in [question] * 10 + [np.zeros_like(question)] * 8:
        cb(block, 800, None, None)
    assert not speaking[0]
    assert len(captured) == 1
    with wave.open(io.BytesIO(captured[0])) as wav:
        assert wav.getnframes() == 18 * 800


def test_quiet_question_and_its_onset_reach_recognition(monkeypatch):
    factory = Mock()
    monkeypatch.setattr("audio.microphone.sd.InputStream", factory)
    mic = MicrophoneStream()
    captured = []
    mic.on_speech_phrase = captured.append
    assert mic.start()
    callback = factory.call_args.kwargs["callback"]
    for level in [0.001] * 3 + [0.004] * 6 + [0.0] * 10:
        block = np.full((800, 1), level, dtype="float32")
        callback(block, len(block), None, None)
    assert len(captured) == 1
    with wave.open(io.BytesIO(captured[0])) as wav:
        initial = np.frombuffer(wav.readframes(2400), dtype="<i2")
        assert (initial == int(.001 * 32767)).all()


def test_hold_to_talk_delivers_phrase_even_with_live_socket():
    import asyncio
    from unittest.mock import AsyncMock
    from audio.manager import AudioManager
    from core.async_bridge import AsyncBridge

    async def check():
        ai, mic = Mock(), Mock()
        ai.is_live_connected = True
        mic.finish_manual_phrase.return_value = b"test question"
        handler = AsyncMock()
        bridge = AsyncBridge(Mock())
        audio = AudioManager(bridge, ai, mic, Mock(), handler, lambda: True, None)
        audio.begin_manual()
        assert audio.finish_manual()
        await audio.task
        handler.assert_awaited_once_with(b"test question")
        assert not audio.watchdog.isActive()
        await bridge.shutdown()

    asyncio.run(check())
