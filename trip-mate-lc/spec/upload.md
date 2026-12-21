# 여행 서류 올리기 화면

## 자리
- 일정 상세 화면 `frontend/src/routes/TripDetail.jsx`의 오른쪽 열, 채팅 칸 아래에 둔다
- 화면은 `frontend/src/components/TripUploads.jsx` 하나. `TripDetail.jsx`가 `<TripUploads key={`uploads-${id}`} tripId={id} />`로 그린다

## 서버로 보내기
- `frontend/src/api.js`의 함수
  - `uploadFile(tripId, file)`은 `POST /api/trips/{tripId}/uploads`로 파일을 보낸다. 요청 본문은 `FormData`로 만든다. 파일을 담는 필드 이름은 `file`이다
  - `getUploads(tripId)`는 `GET /api/trips/{tripId}/uploads`로 안내 문서 목록을 가져온다
  - `getBookings(tripId)`는 `GET /api/trips/{tripId}/bookings`로 예약 목록을 가져온다
  - `addBooking(tripId, booking)`은 `POST /api/trips/{tripId}/bookings`로 예약 하나를 보낸다. 본문은 올리기 응답의 `booking` 그대로. 응답은 `{"saved": true | false}`(같은 예약이 이미 있으면 `false`)
- `uploadFile`은 `fetch`로 따로 부른다. `Content-Type`을 직접 넣지 않는다
- 이미 있는 `api()` 함수는 고치지 않는다
- 서버가 오류로 답하면 서버의 `detail`(한국어)을 오류로 던지고, 화면에 붉은 상자로 보인다

## 서버 응답
- 올리기: `{"kind": "예약 확인서" | "안내 문서" | "관련 없음" | "글 없음", "file_name": "…", "pages": 3, "chunks": 6, "booking": {…} | null, "in_trip": true | false | null}`
  - "글 없음": 글자가 없는 파일(스캔한 PDF · 사진)이 안내 문서였을 때. 쪼개 저장할 글이 없어 저장하지 못했다는 뜻이다. 글자가 없어도 예약 확인서이면 모델이 파일을 직접 보고 "예약 확인서"로 돌려준다
- `booking`: `{"kind": "기차" | "숙소" | "입장권", "title": "…", "start": "YYYY-MM-DD HH:MM", "end": "YYYY-MM-DD HH:MM" | "", "location": "…"}`
- 안내 문서 목록: `[{"file_name": "…"}, …]`
- 예약 목록: `[booking, …]` 시작 일시 순
- 올릴 수 있는 것: PDF, 사진(JPG · PNG · WEBP · GIF). PDF는 10MB · 50쪽 이하, 사진은 5MB 이하

## 화면
- 제목 "여행 서류"와 [여행 서류 올리기] 버튼. 버튼을 누르면 PDF와 사진을 고르는 파일 창이 열린다
- 큰 파일(PDF 10MB · 사진 5MB 초과)은 서버로 보내기 전에 붉은 상자로 알린다
- 올리는 동안 "읽는 중…"이 보이고 버튼은 눌리지 않는다
- 올린 뒤 결과
  - 안내 문서: "`파일 이름` n쪽을 저장했습니다. 채팅에서 물어보세요"
  - 예약 확인서이고 `in_trip`이 참: "예약을 일정에 넣었습니다: `예약 이름`"
  - 예약 확인서이고 `in_trip`이 거짓: 노란 상자 "여행 기간과 날짜가 다릅니다"와 예약 이름 · 시작 일시, [그래도 넣기] [취소]. [그래도 넣기]는 `addBooking` 뒤 예약 목록을 다시 불러온다. 이미 같은 예약이 있으면(`saved`가 거짓) "이미 같은 예약이 있습니다"를 보인다. [취소]는 상자만 닫는다
  - 관련 없음: "여행 서류가 아닙니다"
  - 글 없음: "글자를 읽을 수 없는 파일이라 저장하지 못했습니다. 글자가 선택되는 PDF로 올려 주세요"
- 그 아래 예약 목록(종류 배지 · 예약 이름 · 시작 ~ 끝 · 장소), 다음에 안내 문서 목록(파일 이름). 화면을 열 때와 올린 뒤에 다시 불러온다
- 모양은 지금 화면처럼 Bootstrap 카드

## 바꾸지 않는 것
- `backend/`
- `TripChat.jsx`
