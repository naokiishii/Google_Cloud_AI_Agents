"""
Test state templating with different state values.
Run with: python test_templating.py
"""

import asyncio
from pathlib import Path

from dotenv import load_dotenv

# Load GOOGLE_API_KEY from this agent's .env (adk web/run do this for you).
load_dotenv(Path(__file__).parent / '.env')

from agent import root_agent  # noqa: E402
from google.adk.events import Event, EventActions  # noqa: E402
from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai.types import Content, Part  # noqa: E402

APP_NAME = 'greeter_app'
USER_ID = 'user1'
SESSION_ID = 'session1'


async def ask(runner: Runner, text: str) -> None:
  """Send one message and print the agent's final reply."""
  async for event in runner.run_async(
      user_id=USER_ID,
      session_id=SESSION_ID,
      new_message=Content(role='user', parts=[Part(text=text)]),
  ):
    if event.is_final_response() and event.content and event.content.parts:
      print(f"Agent response: {event.content.parts[0].text}")


async def get_state(session_service: InMemorySessionService) -> dict:
  """Fetch a fresh copy of the session; earlier copies don't see updates."""
  session = await session_service.get_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
  )
  return session.state


async def set_state(session_service: InMemorySessionService, **changes) -> None:
  """Persist state changes by appending an event with a state_delta.

  Editing the dict from get_state() only changes a copy, so it is not saved.
  """
  session = await session_service.get_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
  )
  await session_service.append_event(
      session, Event(author='user', actions=EventActions(state_delta=changes))
  )


async def main() -> None:
  session_service = InMemorySessionService()
  await session_service.create_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID,
      state={'user_name': 'there', 'user_language': 'English', 'membership_tier': 'free'},
  )
  runner = Runner(
      agent=root_agent, app_name=APP_NAME, session_service=session_service
  )

  # Test 1: No state set (all defaults)
  print('=== Test 1: No state (all defaults) ===')
  await ask(runner, 'Hello')
  
  # Test 2: Set user name only
  print('=== Test 2: Set user name only ===')
  await set_state(session_service, user_name='Alex')
  print(f"State: {await get_state(session_service)}")
  await ask(runner, 'Hello again')

  # Test 3: Set all state values
  print('=== Test 3: With all state values ===')
  await set_state(
      session_service,
      user_name='Alex',
      user_language='Spanish',
      membership_tier='premium',
  )
  print(f"State: {await get_state(session_service)}")
  await ask(runner, 'Hola de nuevo')
  
  print('=== Current state ===')
  state = await get_state(session_service)
  print(state)

if __name__ == '__main__':
  asyncio.run(main())
