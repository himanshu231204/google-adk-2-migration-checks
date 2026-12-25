import asyncio
import logging
import warnings
from importlib.metadata import version

from google.adk.agents import LlmAgent
from google.adk.models import BaseLlm, LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types

warnings.simplefilter("ignore")
logging.disable(logging.CRITICAL)
ADK = version("google-adk")


class FakeModel(BaseLlm):
    """Prints the history it receives, then answers."""

    async def generate_content_async(self, llm_request, stream=False):
        print(f"{ADK} model sees:",
              [c.parts[0].text for c in llm_request.contents])
        yield LlmResponse(content=types.Content(
            role="model", parts=[types.Part(text=f"answer from {ADK}")]))


async def main():
    service = DatabaseSessionService(db_url="sqlite+aiosqlite:///sessions.db")
    key = dict(app_name="demo", user_id="u1", session_id="s1")
    if await service.get_session(**key) is None:
        await service.create_session(**key)
    runner = Runner(
        app_name="demo", session_service=service,
        agent=LlmAgent(name="helper", model=FakeModel(model="fake")))
    message = types.Content(
        role="user", parts=[types.Part(text=f"question on {ADK}")])
    async for _ in runner.run_async(
            user_id="u1", session_id="s1", new_message=message):
        pass


asyncio.run(main())
