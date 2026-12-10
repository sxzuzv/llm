const BASE_URL = "http://localhost:8000";

export async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(BASE_URL + path, {
      ...options,
      headers: { "Content-Type": "application/json", ...options.headers },
    });
  } catch {
    throw new Error("서버에 연결할 수 없습니다. 잠시 후 다시 시도해 주세요.");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "요청에 실패했습니다.");
  }
  return res.status === 204 ? null : res.json();
}

export async function chatStream(message, threadId, onText, onSources) {
  const res = await fetch(BASE_URL + '/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({message: message, thread_id: threadId})
  })

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()

    if (done) {
      break
    }

    buffer = buffer + decoder.decode(value, { stream: true })

    const parts = buffer.split('\n\n')
    buffer = parts.pop()

    for (const part of parts) {
      if (part.startsWith("data: ")) {
        const data = JSON.parse(part.slice(6))
        if (data.text) {
          onText(data.text)
        }
        if (data.sources) {
          onSources(data.sources)
        }
      }
    }
  }
}
