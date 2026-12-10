# 채팅 화면

## 서버로 보내기
- `frontend/src/api.js` — `chatStream(messages, onText, onSources)`
- `frontend/src/routes/Chat.jsx` — 서버에 보낼 목록은 변수 `sendMessages` 하나로 만들고 `chatStream(sendMessages, …)`로 부른다
- `sendMessages`의 줄마다 `role` · `content`만 담는다

## 서버에서 받기
- 글 조각 `data: {"text": "…"}` → `onText(text)`
- 답 끝 `data: {"sources": ["글 이름", …]}` → `onSources(sources)` 한 번

## 바꾸지 않는 것
- `backend/`