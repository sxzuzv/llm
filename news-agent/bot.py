import base64
import io
import uuid

import discord
from langchain_core.messages import convert_to_messages
from langgraph_sdk import get_client

from approval import APPROVE, UNCLEAR, describe, judge
from config import settings
from voice import listen, speak

intents = discord.Intents.default()
intents.message_content = True

VOICE_RULE = '''
사용자가 음성 파일로 전달받을 답을 생성한다.
두 문장 안으로 요약하고, 링크와 목록, 기호 등은 사용하지 않는다.
'''

client = discord.Client(intents=intents)

langgraph = get_client(url='http://localhost:2024')


@client.event
async def on_ready():
    print(f'We have logged in as {client.user}')


@client.event
async def on_message(message):
    if message.author.bot:
        return

    # 답변을 보낼 때까지 '입력 중...'을 표시한다
    # discord.py가 주기적으로 다시 보내고, 블록을 벗어나면(오류 포함) 멈춘다
    async with message.channel.typing():
        await reply(message)


async def reply(message):
    print('디스코드에서: ', message.author, message.author.id, message.channel.id, message.content)

    user_id = str(message.author.id)
    thread_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f'{message.channel.id}-{user_id}'))

    print('thread: ', thread_id, 'user: ', user_id)

    # 음성 파일이 들어온 경우: 텍스트로 바꿔서 명령으로 사용
    text = message.content
    is_voice = False
    for attachment in message.attachments:
        # content_type은 None일 수 있다
        if (attachment.content_type or '').startswith('audio/'):
            is_voice = True
            text = await listen(await attachment.read(), attachment.content_type)
            await message.channel.send('음성명령 : ' + text)

    await langgraph.threads.create(thread_id=thread_id, if_exists='do_nothing')

    if text == '새 대화':
        await langgraph.threads.delete(thread_id)
        await message.channel.send('새 대화를 시작합니다.')
        return

    state = await langgraph.threads.get_state(thread_id)

    if state['interrupts'] and is_voice:
        await message.channel.send('승인은 음성으로 처리할 수 없습니다. "승인"이라고 입력해주세요.')
        return

    if state['interrupts']:
        # 승인 대기 중인 경우: 이번 메시지를 승인/거절 답변으로 처리
        requests = state['interrupts'][0]['value']['action_requests']
        verdict = judge(text)

        # 애매하면 실행하지도 거절하지도 않고, 승인 대기 상태로 둔 채 다시 묻는다
        if verdict == UNCLEAR:
            lines = '\n'.join(describe(request) for request in requests)
            question = (
                f'{lines}\n진행할까요? 진행하려면 "승인", 그만두려면 "취소"라고 답해주세요.'
                ' 고칠 내용은 "아니, ..."로 알려주세요.'
            )
            await message.channel.send(question[:2000])
            return

        if verdict == APPROVE:
            decision = {'type': 'approve'}
            # 실행 전에 어떤 작업을 하는지 보여준다
            for request in requests:
                await message.channel.send('승인 확인, 실행합니다 - ' + describe(request))
        else:
            decision = {'type': 'reject', 'message': text}

        # 승인을 기다리는 도구 호출 개수만큼 답을 보내야 한다
        decisions = []
        for request in requests:
            decisions.append(decision)

        if is_voice:
            content.append({'type': 'text', 'text': VOICE_RULE})

        result = await langgraph.runs.wait(
            thread_id,
            'news',
            command={'resume': {'decisions': decisions}},
            context={'user_id': user_id}
        )

    else:
        content = []
        # 사진만 보내면 text가 비어있고, 빈 text 블록은 API 에러가 난다
        if text:
            content.append({'type': 'text', 'text': text})

        # 사진이 들어온 경우
        for attachment in message.attachments:
            if (attachment.content_type or '').startswith('image/'):
                data = await attachment.read()
                content.append({
                    'type': 'image',
                    'base64': base64.b64encode(data).decode(),
                    'mime_type': attachment.content_type
                })

        # 스티커, 지원하지 않는 파일만 온 경우
        if not content:
            return

        result = await langgraph.runs.wait(
            thread_id,
            'news',
            input={'messages': [{'role': 'user', 'content': content}]},
            context={'user_id': user_id}
        )

    if '__interrupt__' in result:
        # 도구 실행 전에 멈춘 경우: 실행할 내용을 보여주고 승인을 받는다
        answer = ''
        for request in result['__interrupt__'][0]['value']['action_requests']:
            answer += request['name'] + '\n'
            for name, value in request['args'].items():
                answer += f'{name}: {value}\n'

        answer += '\n이대로 진행할까요? 진행하려면 "승인"이라고 답해주세요.'
    else:
        answer = convert_to_messages(result['messages'])[-1].text

    for start in range(0, len(answer), 2000):
        await message.channel.send(answer[start: start+2000])

    if is_voice and '__interrupt__' not in result:
        data = await speak(answer)
        await message.channel.send('AI로 생성한 음성입니다.', file=discord.File(io.BytesIO(data), filename='answer.wav'))

client.run(settings.DISCORD_BOT_TOKEN)


# discord (앱) - discord bot => langgraph server