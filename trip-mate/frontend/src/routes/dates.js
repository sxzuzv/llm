// 날짜 도우미. 서버 값은 "2026-05-01T09:00:00"(일시), "2026-05-01"(날짜) 모양이다.
// Date 객체의 시간대에 휘둘리지 않도록 글자 그대로 다루고, 계산할 때만 Date 를 쓴다.

export const pad = (n) => String(n).padStart(2, "0");

export function toDateStr(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function parseDateStr(s) {
  const [y, m, d] = s.split("-").map(Number);
  return new Date(y, m - 1, d);
}

// "2026-05-01T09:00:00" → "2026.05.01 09:00"
export function formatDateTime(iso) {
  return `${iso.slice(0, 10).replaceAll("-", ".")} ${iso.slice(11, 16)}`;
}

// "2026-05-01T09:00:00" 또는 "2026-05-01" → "2026.05.01"
export function formatDate(s) {
  return s.slice(0, 10).replaceAll("-", ".");
}

// 시작일부터 종료일까지 날짜 글자 목록. 너무 길거나 거꾸로면 빈 목록
export function dateRange(startStr, endStr, max = 366) {
  if (!startStr || !endStr || endStr < startStr) return [];
  const days = [];
  const d = parseDateStr(startStr);
  const end = parseDateStr(endStr);
  while (d <= end && days.length < max) {
    days.push(toDateStr(d));
    d.setDate(d.getDate() + 1);
  }
  return days;
}
