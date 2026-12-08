const BASE_URL = "http://localhost:8000";

// 서버 요청은 모두 여기서 한다. 실패하면 서버가 준 detail(한국어 메시지)을 오류로 던진다.
export async function api(path, options = {}) {
  let res;
  try {
    res = await fetch(BASE_URL + path, {
      ...options,
      headers: { "Content-Type": "application/json", ...options.headers },
    });
  } catch {
    throw new Error("서버에 연결하지 못했어요. 서버가 켜져 있는지 확인해 주세요.");
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : "알 수 없는 오류가 났어요.");
  }
  return data;
}
