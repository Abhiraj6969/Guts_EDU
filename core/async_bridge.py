"""Task ownership for the application's single qasync event loop."""
import asyncio
import logging
import threading
import traceback

log = logging.getLogger(__name__)


class AsyncBridge:
    def __init__(self, on_error, loop=None):
        self.on_error = on_error
        self.loop = loop
        self.owner = threading.get_ident()
        self.tasks = set()
        self.closed = False

    def spawn(self, coroutine):
        """Schedule from a Qt slot on the UI thread, including before loop startup."""
        if self.closed:
            coroutine.close()
            return None
        try:
            if threading.get_ident() != self.owner:
                raise RuntimeError("Use post from another thread")
            if self.loop is None:
                self.loop = asyncio.get_running_loop()
            task = self.loop.create_task(coroutine)
        except Exception:
            coroutine.close()
            raise
        self.tasks.add(task)
        task.add_done_callback(self._finished)
        return task

    def post(self, factory, *args):
        """Dispatch a coroutine factory from an audio/worker thread without creating it there."""
        if self.closed:
            return
        def dispatch():
            if not self.closed:
                try:
                    self.spawn(factory(*args))
                except Exception as exc:
                    self.report(factory.__name__, exc)
        self.loop.call_soon_threadsafe(dispatch)

    def _finished(self, task):
        self.tasks.discard(task)
        if not task.cancelled():
            exc = task.exception()
            if exc is not None:
                self.report(task.get_coro().__name__, exc)

    def loop_error(self, loop, context):
        exc = context.get("exception")
        if exc is not None:
            self.report("event_loop_callback", exc)
        else:
            log.error("Event loop reported a callback failure")

    def report(self, operation, exc):
        # Log code locations, never exception messages, request bodies, or local variables.
        frames = traceback.extract_tb(exc.__traceback__)
        trace = " > ".join(f"{frame.name}:{frame.lineno}" for frame in frames)
        log.error("%s failed (%s) at %s", operation, type(exc).__name__, trace)
        if not self.closed:
            self.on_error("An operation could not finish. Please try again.")

    async def shutdown(self):
        self.closed = True
        current = asyncio.current_task()
        tasks = [task for task in self.tasks if task is not current and not task.done()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
