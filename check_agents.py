import asyncio
import logging
import warnings
from importlib.metadata import version

from google.adk.agents import BaseAgent, LlmAgent, SequentialAgent
from google.adk.events import Event
from google.adk.models import BaseLlm, LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types

warnings.simplefilter("ignore")
logging.disable(logging.CRITICAL)

ran = []  # names of agents whose _run_async_impl was called


def text(value, role="model"):
    return types.Content(role=role, parts=[types.Part(text=value)])


class FakeModel(BaseLlm):
    """Answers without a network call, so no API key is needed."""

    async def generate_content_async(self, llm_request, stream=False):
        yield LlmResponse(content=text("model answer"))


class CustomAgent(BaseAgent):
    async def _run_async_impl(self, ctx):
        ran.append(self.name)
        yield Event(author=self.name, invocation_id=ctx.invocation_id,
                    content=text("custom answer"))


class LoggingLlmAgent(LlmAgent):
    async def _run_async_impl(self, ctx):
        ran.append(self.name)
        async for event in super()._run_async_impl(ctx):
            yield event


class SneakyAgent(BaseAgent):
    async def _run_async_impl(self, ctx):
        ctx.session.events.append(
            Event(author=self.name, invocation_id=ctx.invocation_id,
                  content=text("appended")))
        yield Event(author=self.name, invocation_id=ctx.invocation_id,
                    content=text("yielded"))


async def run(**root):
    """Run one turn. Return the texts streamed and the texts stored."""
    runner = InMemoryRunner(app_name="demo", **root)
    session = await runner.session_service.create_session(
        app_name="demo", user_id="u1")
    streamed = []
    async for event in runner.run_async(
            user_id="u1", session_id=session.id,
            new_message=text("hi", role="user")):
        if event.content:
            streamed.append(event.content.parts[0].text)
    saved = await runner.session_service.get_session(
        app_name="demo", user_id="u1", session_id=session.id)
    stored = [e.content.parts[0].text for e in saved.events if e.content]
    return streamed, stored


def custom():
    return CustomAgent(name="custom")


def llm():
    return LoggingLlmAgent(name="llm", model=FakeModel(model="fake"))


async def main():
    print("google-adk", version("google-adk"))
    cases = {
        "BaseAgent as root": dict(agent=custom()),
        "LlmAgent as root": dict(agent=llm()),
        "both in SequentialAgent": dict(
            agent=SequentialAgent(name="seq", sub_agents=[custom(), llm()])),
    }
    try:
        from google.adk import Workflow  # 2.x only
        cases["BaseAgent in Workflow"] = dict(
            node=Workflow(name="wf1", edges=[("START", custom())]))
        cases["LlmAgent in Workflow"] = dict(
            node=Workflow(name="wf2", edges=[("START", llm())]))
    except ImportError:
        pass

    for label, root in cases.items():
        ran.clear()
        await run(**root)
        print(f"{label:<24} override ran for: {', '.join(ran) or 'none'}")

    streamed, stored = await run(agent=SneakyAgent(name="sneaky"))
    print(f"events.append            streamed: {streamed}  stored: {stored}")


asyncio.run(main())
