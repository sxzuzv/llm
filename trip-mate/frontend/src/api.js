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


export async function chatStream(messages) {
  const res = await fetch(BASE_URL + '/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messages: messages })
  });

  const text = await res.text();
  return text;
}
