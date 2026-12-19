"""Provider used by the resilience demonstration and failure tests."""

from app.resilience.remote import RemoteFailure


class MockProvider:
    def __init__(self, scenario):
        self.scenario = scenario
        self.calls = 0

    async def stream(self, messages):
        self.calls += 1
        if self.scenario == "offline":
            raise ConnectionError("Simulated disconnection")
        if self.scenario in ("429", "503"):
            raise RemoteFailure(int(self.scenario), daily=self.scenario == "429")
        yield "A simulated provider answered the demonstration request."

    async def answer(self, messages):
        return "".join([text async for text in self.stream(messages)])
