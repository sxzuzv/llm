function toDay(dateText) {
  const [y, m, d] = dateText.split("-").map(Number);
  return Date.UTC(y, m - 1, d) / 86400000;
}

export function dayCount(start, end) {
  return toDay(end) - toDay(start) + 1;
}

export function formatPeriod(start, end) {
  return `${start} ~ ${end} (${dayCount(start, end)}일)`;
}
