# This example requires the 'message_content' intent.

import discord
from config import settings
from langgraph_sdk import get_client
import uuid
from langchain_core.messages import convert_to_messages

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

langgraph = get_client(url='http://localhost:2024')

@client.event
async def on_ready():
    print(f'We have logged in as {client.user}')

@client.event
async def on_message(message):
    if message.author.bot:
        return

    print('디스코드에서: ', message.author, message.author.id, message.channel.id, message.content)

    user_id = str(message.author.id)
    thread_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{message.channel.id}-{user_id}'))
    
    print('thread: ', thread_id, 'user: ', user_id)
    
    result = await langgraph.runs.wait(
        thread_id,
        'news',
        input={'messages': [{'role': 'user', 'content': message.content}]},
        if_not_exists='create',
        context={'user_id': user_id}
    )

    # answer = result['messages'][-1]['content']
    answer = convert_to_messages(result['messages'])[-1].text

    for start in range(0, len(answer), 2000):
        await message.channel.send(answer[start: start+2000])


client.run(settings.DISCORD_BOT_TOKEN)



# discord (앱) - discord bot => langgraph server