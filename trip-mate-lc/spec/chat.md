# 채팅 화면

## 자리
- 채팅은 일정 상세 화면 안에 둔다. `frontend/src/routes/TripDetail.jsx`의 오른쪽 열이고, `<TripChat key={`chat-${id}`} tripId={id} onDone={…} />`로 그린다(같은 부모 안의 `TripUploads`와 key가 겹치지 않게 앞에 이름을 붙인다)
- 채팅 칸은 `frontend/src/components/TripChat.jsx` 하나. 말풍선 모양은 `frontend/src/chat.css`를 쓴다
- 메뉴의 "채팅" · `/chat` 주소 · `frontend/src/routes/Chat.jsx`는 없다

## 말풍선
- `TripChat.jsx`의 말풍선 목록은 `const [messages, setMessages] = useState([])` 하나에 둔다
- 줄마다 `{ role: 'user' | 'assistant', content: '…', sources?: [...] }` 모양으로 담는다

## 서버와 주고받기
- `frontend/src/api.js`
  - `getChatHistory(tripId)` — `GET /api/trips/{tripId}/chat`. 이전 대화 `[{role, content}, …]`. 대화가 없으면 `[]`
  - `chatStream(message, tripId, onText, onSources)` — `POST /api/trips/{tripId}/chat`. 인자는 이 넷만 둔다. 요청 본문은 `{"message": …}`
- 화면을 열 때 `getChatHistory`로 이전 대화를 불러온다
- 질문을 보낼 때는 방금 친 질문 하나와 `tripId`로 `chatStream`을 부른다
- 서버가 오류로 답하면(없는 일정 404 · 빈 메시지 422 등) `chatStream`이 서버의 `detail`을 오류로 던지고, 채팅 칸 아래에 붉은 상자로 보인다

## 서버에서 받기
- 글 조각 `data: {"text": "…"}` → `onText(text)`
- 답 끝 `data: {"sources": ["글 이름", …]}` → `onSources(sources)` 한 번

## 답이 끝난 뒤
- `TripChat.jsx`는 답이 끝나면(오류로 끊겼을 때도) `onDone()`을 부른다. 에이전트가 일정을 이미 바꿨을 수 있기 때문이다
- `TripDetail.jsx`의 `onDone`은 일정을 다시 불러온다

## 바꾸지 않는 것
- `backend/`
