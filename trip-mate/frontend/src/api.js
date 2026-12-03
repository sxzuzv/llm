const BASE_URL = "http://localhost:8000";

// 서버에 요청하는 곳은 여기 한 곳이다.
// 사용: const places = await api("/api/places");
// 실패하면 서버가 준 detail(한국어 오류 메시지)을 Error 로 던진다.
export async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(BASE_URL + path, options);
  } catch {
    throw new Error("서버에 연결할 수 없습니다.");
  }

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    throw new Error(data?.detail || "요청에 실패했습니다.");
  }
  return data;
}


export async function chatStream(messages, onText) {
  const res = await fetch(BASE_URL + '/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messages: messages })
  });

  // 받은 조각 읽기
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read(); // 읽었을 때 'done' 이라면 마지막 도달이라는 의미

    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    
    const parts = buffer.split('\n\n'); // 잘라서 배열로 만든다.
    buffer = parts.pop(); // 마지막 조각을 꺼내서 원본 buffer 에 넣는다.

    // 필요한 응답 내용(글)만 꺼내기
    for (const part of parts) {
      if (part.startsWith("data: ")) {
        // event 로 시작하는 값은 포함해선 안 된다.
        const data = JSON.parse(part.slice(6)); // data: {...} 에서 'data: ' 구간을 자른다. > {"text": "..."}
        
        if (data.text) {
          onText(data.text);
        }
      }
    }
  }
}


export async function planStream(request, onKeyword) {
  const res = await fetch(BASE_URL + '/api/plan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ request: request })
  });

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let plan = '';

  while (true) {
    const { done, value } = await reader.read();

    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    
    const parts = buffer.split('\n\n');
    buffer = parts.pop();

    for (const part of parts) {
      if (part.startsWith("data: ")) {
        const data = JSON.parse(part.slice(6));

        if (data.keyword) {
          // "박물관" 검색 중
          onKeyword(data.keyword);
        }

        if (data.plan) {
          plan = data.plan;
        }
      }
    }
  }

  return plan;
}