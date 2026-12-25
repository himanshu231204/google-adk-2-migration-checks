import asyncio
import logging

from google.adk import Workflow
from google.adk.runners import InMemoryRunner
from google.adk.workflow import RetryConfig, node
from google.genai import types

logging.disable(logging.CRITICAL)
calls = {"catches": 0, "raises": 0}
retry = RetryConfig(max_attempts=3, initial_delay=0.01)


def flaky(name):
    """Fails twice, then works."""
    calls[name] += 1
    if calls[name] < 3:
        raise ConnectionError("timeout")
    return "order found"


@node(retry_config=retry)
def catches(node_input):
    try:
        return flaky("catches")
    except Exception as error:
        return f"error: {error}"


@node(retry_config=retry)
def raises(node_input):
    return flaky("raises")


async def run(step):
    runner = InMemoryRunner(
        app_name="demo", node=Workflow(name="wf", edges=[("START", step)]))
    session = await runner.session_service.create_session(
        app_name="demo", user_id="u1")
    message = types.Content(role="user", parts=[types.Part(text="hi")])
    output = None
    async for event in runner.run_async(
            user_id="u1", session_id=session.id, new_message=message):
        if event.output is not None:
            output = event.output
    return output


async def main():
    for step in (catches, raises):
        output = await run(step)
        print(f"{step.name:<8} calls: {calls[step.name]}  output: {output}")


asyncio.run(main())
