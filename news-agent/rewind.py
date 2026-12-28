import asyncio
import sys

from langchain_core.messages import convert_to_messages
from langgraph_sdk import get_client


async def main():
    client = get_client(url='http://localhost:2024')
    thread_id = sys.argv[2]

    # uv run python rewind.py list <thread_id>
    if sys.argv[1] == 'list':
        for state in await client.threads.get_history(thread_id, limit=20):
            messages = state['values'].get('messages', [])
            names = []
            if state['next'] == ['tools']:
                for call in messages[-1]['tool_calls']:
                    names.append(call['name'])
            print(state['checkpoint']['checkpoint_id'], state['next'], names)

    # uv run python rewind.py run <thread_id> <checkpoint> <user_id>
    if sys.argv[1] == 'run':
        result = await client.runs.wait(
            thread_id,
            'news',
            input=None,
            context={'user_id': sys.argv[4]},
            checkpoint_id=sys.argv[3]
        )
        print(convert_to_messages(result['messages'])[-1].text)

asyncio.run(main())