"""
Test state namespaces to see persistence differences.
Run with: python namespace_demo/test_namespaces.py

Namespaces:
  app:   shared by every user and session of this app
  user:  shared by every session of the same user
  (none) this session only
  temp:  this turn only, never saved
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

APP_NAME = 'namespace_demo_app'
USER_ID = 'user1'
SESSION_ID = 'session1'


async def ask(runner: Runner, text: str, session_id: str = SESSION_ID) -> None:
  """Send one message and print the agent's final reply."""
  async for event in runner.run_async(
      user_id=USER_ID,
      session_id=session_id,
      new_message=Content(role='user', parts=[Part(text=text)]),
  ):
    if event.is_final_response() and event.content and event.content.parts:
      print(f"Agent response:\n{event.content.parts[0].text}\n")


async def get_state(
    session_service: InMemorySessionService, session_id: str = SESSION_ID
) -> dict:
  """Fetch a fresh copy of the session; earlier copies don't see updates."""
  session = await session_service.get_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=session_id
  )
  return session.state


async def set_state(
    session_service: InMemorySessionService,
    session_id: str = SESSION_ID,
    **changes,
) -> None:
  """Persist state changes by appending an event with a state_delta.

  Editing the dict from get_state() only changes a copy, so it is not saved.
  """
  session = await session_service.get_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=session_id
  )
  await session_service.append_event(
      session, Event(author='user', actions=EventActions(state_delta=changes))
  )


def show(state: dict, *keys: str) -> None:
  print(f"Full state: {state}")
  for key in keys:
    print(f"{key}: {state.get(key)}")


async def main() -> None:
  session_service = InMemorySessionService()
  await session_service.create_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
  )
  runner = Runner(
      agent=root_agent, app_name=APP_NAME, session_service=session_service
  )

  # Set all four namespace types (keys need string values, not dict access)
  print('=== Setting state in all namespaces ===')
  await set_state(
      session_service,
      **{
          'app:name': 'Namespace Demo',
          'app:version': '2.0',
          'user:theme': 'dark',
          'topic': 'state management',
          'temp:step': 'initialization',  # Dropped: temp: is never saved
      },
  )
  print(f"State before run: {await get_state(session_service)}\n")

  # Turn 1
  print('=== Running agent (Turn 1) ===')
  await ask(runner, 'Show me the namespace values')

  print('=== State after Turn 1 ===')
  show(
      await get_state(session_service),
      'temp:step',  # Should be GONE
      'topic',  # Should persist
      'user:theme',  # Should persist
      'app:version',  # Should persist
  )

  # Turn 2, same session
  print('\n=== Simulating Turn 2 (same session) ===')
  await ask(runner, 'Check state again')

  print('=== State after Turn 2 ===')
  show(
      await get_state(session_service),
      'temp:step',  # Still GONE
      'topic',  # Still here (session state)
      'user:theme',  # Still here (user state)
  )

  # New session for the same user
  print('\n=== Simulating NEW Session (session2) ===')
  await session_service.create_session(
      app_name=APP_NAME,
      user_id=USER_ID,  # Same user
      session_id='session2',  # Different session
  )
  print('New session state:')
  show(
      await get_state(session_service, 'session2'),
      'topic',  # Should be GONE (session-scoped)
      'user:theme',  # Should PERSIST (user-scoped)
      'app:version',  # Should PERSIST (app-scoped)
  )


if __name__ == '__main__':
  asyncio.run(main())
