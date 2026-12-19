import asyncio
import threading
from unittest.mock import AsyncMock, Mock, patch

import httpx
from core.async_bridge import AsyncBridge
from core.ai_manager import AIManager
from core.config import AppConfig
from storage.learning_profile import StudentProfile


def test_bridge_thread_dispatch_failure_redaction_and_shutdown(caplog):
    async def exercise():
        notified = []
        bridge = AsyncBridge(notified.append, asyncio.get_running_loop())
        ran = asyncio.Event()
        async def failure():
            ran.set()
            raise RuntimeError("private notes and test credential")
        worker = threading.Thread(target=bridge.post, args=(failure,))
        worker.start()
        worker.join()
        await asyncio.wait_for(ran.wait(), 1)
        await asyncio.sleep(0)
        assert notified and "RuntimeError" in caplog.text
        assert "private notes" not in caplog.text
        started = asyncio.Event()
        cleaned = asyncio.Event()
        async def pending():
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaned.set()
        task = bridge.spawn(pending())
        await started.wait()
        await bridge.shutdown()
        assert task.cancelled() and cleaned.is_set()
        assert bridge.spawn(pending()) is None
        await asyncio.sleep(0)
        assert not bridge.tasks and len(notified) == 1
    asyncio.run(exercise())


def test_nvidia_route_uses_explicit_provider_and_grounded_context(tmp_path):
    cfg = AppConfig(data_dir=tmp_path, text_provider="nvidia", nvidia_model="sample-model", nvidia_api_key="test")
    client = Mock()
    search, adaptive, memory = Mock(), Mock(), Mock()
    search.find.return_value = "[1] Sample passage"
    adaptive.get_weak_topics.return_value = []
    memory.build_memory_context.return_value = ""
    manager = AIManager(cfg, client, search, adaptive, memory)
    def handler(request):
        assert request.url.host == "integrate.api.nvidia.com"
        assert request.headers["Authorization"] == "Bearer test"
        assert b"Sample passage" in request.content
        return httpx.Response(200, json={"choices": [{"message": {"content": "Explanation [1]"}}]})
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    with patch("core.ai_manager.httpx.AsyncClient", return_value=http):
        assert asyncio.run(manager.text(StudentProfile(), "question", "")) == ("[1] Sample passage", "Explanation [1]")
    client.ask_text.assert_not_called()


def test_exit_confirmation_on_real_qasync_loop(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QMessageBox
    import qasync
    from ui import dashboard
    from core.orchestrator import GutsOrchestrator
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    monkeypatch.setattr(dashboard, "HAS_WEBENGINE", False)
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)
    async def exercise():
        engine = GutsOrchestrator(AppConfig(data_dir=tmp_path))
        engine.tts.speak = Mock()
        engine.ai.stop_live = AsyncMock()
        engine.profile.parent_accountability = False
        engine.dashboard.show()
        engine.session_id = engine.store.create_session(20)
        finished = asyncio.Event()
        engine.session_finished.connect(finished.set)
        engine._request_exit()
        await asyncio.sleep(.02)
        dialog = engine.dashboard.findChild(QMessageBox)
        assert dialog and dialog.isVisible()
        dialog.button(QMessageBox.No).click()
        await asyncio.sleep(.02)
        assert not engine._session_ended and engine.dashboard.isVisible()
        engine._request_exit()
        await asyncio.sleep(.02)
        dialog = next(d for d in engine.dashboard.findChildren(QMessageBox) if d.isVisible())
        dialog.button(QMessageBox.Yes).click()
        await asyncio.wait_for(finished.wait(), 2)
        engine.ai.stop_live.assert_awaited_once()
        assert engine.bridge.closed and not engine.dashboard.isVisible()
    try:
        with loop:
            loop.run_until_complete(exercise())
    finally:
        asyncio.set_event_loop(None)

def test_camera_revocation_discards_pending_check(monkeypatch):
    from vision.manager import VisionManager
    import vision.manager as vision_module
    monkeypatch.setattr(vision_module, "QTimer", Mock)
    async def run():
        bridge = AsyncBridge(Mock())
        reply_started = asyncio.Event()
        started = asyncio.Event()
        finished = asyncio.Event()
        ai = Mock(is_configured=True)
        async def analyze(*args):
            reply_started.set()
            await asyncio.Event().wait()
        ai.analyze_image_bytes = analyze
        speak = Mock()
        vision = VisionManager(bridge, ai, lambda: True, speak, None)
        vision.camera = Mock()
        vision.camera.start.return_value = True
        vision.camera.capture_frame_jpeg.return_value = b"synthetic"
        vision.enable_camera(True, lambda active: started.set())
        await asyncio.wait_for(started.wait(), 1)
        vision.check_camera()
        await asyncio.wait_for(reply_started.wait(), 1)
        vision.enable_camera(False, lambda active: finished.set())
        await asyncio.wait_for(finished.wait(), 1)
        assert not vision.enabled
        speak.assert_not_called()
        vision.close()
        await bridge.shutdown()
        await vision.wait_closed()
    asyncio.run(run())


def test_audio_queue_is_bounded_and_ordered_during_slow_send(monkeypatch):
    import audio.manager as audio_module
    monkeypatch.setattr(audio_module, "QTimer", Mock)
    async def run():
        bridge = AsyncBridge(Mock())
        ai = Mock(is_live_connected=True)
        entered, release = asyncio.Event(), asyncio.Event()
        seen = []
        async def send(chunk):
            entered.set()
            await release.wait()
            seen.append(chunk)
        ai.send_audio_pcm = send
        manager = audio_module.AudioManager(bridge, ai, Mock(), Mock(), AsyncMock(), lambda: True, None)
        manager.pcm(b"start")
        await entered.wait()
        for i in range(40):
            manager.pcm(bytes([i]))
        assert len(manager.chunks) == 20
        release.set()
        await manager.sender
        assert seen == [b"start"] + [bytes([i]) for i in range(20,40)]
        manager.close()
        await bridge.shutdown()
    asyncio.run(run())
