# trip-mate 유사도 검색

## 서버
- `GET /api/places/similar?q=문장` — 문장과 뜻이 비슷한 장소 5곳 (가까운 순)
- 응답은 목록(`GET /api/places`)의 `items`와 같은 카드 모양의 배열이다:
  `contentid` · `contenttypeid` · `title` · `addr1` · `firstimage` · `cpyrhtDivCd` · `liked` · `like_count` · `trip_names`
- `embedding`이 비어 있는 장소는 결과에서 뺀다
