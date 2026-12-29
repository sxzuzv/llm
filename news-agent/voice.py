import base64

from google import genai

from config import settings

gemini = genai.Client(
    api_key=settings.GEMINI_API_KEY,
    http_options={'api_version': 'v1beta'}
)

WORDS = ['FastAPI', 'CORS', 'React', 'useEffect', 'LangGraph', 'Python']


async def listen(data, mime_type):
    result = await gemini.aio.interactions.create(
        model='gemini-transcribe-1',
        input=[{
            'type': 'audio',
            'data': base64.b64encode(data).decode(),
            'mime_type': mime_type
        }],
        generation_config={'transcription_config': {'custom_vocabulary': WORDS}}
    )
    return result.output_text


async def speak(text: str):
    result = await gemini.aio.interactions.create(
        model='gemini-3.8-flash-lite-tts',
        input=text,
        response_format={'type': 'audio'},
        generation_config={'speech_config': [{'voice': 'Kore'}]}
    )
    return base64.b64decode(result.output_audio.data)