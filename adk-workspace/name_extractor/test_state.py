"""
Test script to see state access directly.
Run with: python name_extractor/test_state.py
"""

import asyncio
from pathlib import Path

from dotenv import load_dotenv

# Load GOOGLE_API_KEY from this agent's .env (adk web/run do this for you).
load_dotenv(Path(__file__).parent / '.env')

from agent import root_agent  # noqa: E402
from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai.types import Content, Part  # noqa: E402

APP_NAME = 'name_extractor_app'
USER_ID = 'test_user'
SESSION_ID = 'test_session'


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


async def main() -> None:
  session_service = InMemorySessionService()
  await session_service.create_session(
      app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
  )
  runner = Runner(
      agent=root_agent, app_name=APP_NAME, session_service=session_service
  )

  print('=== Running agent ===')
  await ask(runner, 'Hi, my name is Alex Johnson')

  # Access state programmatically (after the run)
  state = await get_state(session_service)
  print('\n=== State after execution ===')
  print(f"Full state: {state}")
  print(f"Extracted name: {state.get('user_name')}")

  # Your code can now make decisions based on state
  if state.get('user_name'):
    print('✅ Name was successfully extracted and stored!')
  else:
    print('❌ Name extraction failed')

  # Test accessing in subsequent turns
  print('\n=== Simulating second turn ===')
  first_name = state.get('user_name')
  await ask(runner, "What's my name?")

  state = await get_state(session_service)
  print(f"\nState now contains: {state.get('user_name')}")
  if state.get('user_name') and first_name:
    print('✅ State persists across turns!')
  else:
    print('❌ State was not kept')


if __name__ == '__main__':
  asyncio.run(main())
