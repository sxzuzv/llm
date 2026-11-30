#!/bin/sh
# Stop 훅: 응답을 끝내기 전에 backend/에서 pytest를 돌린다.
# - 통과하면 그대로 종료
# - 실패하면 종료 코드 2 + 실패 내용을 stderr로 내보내 Claude가 계속 작업하게 한다
# - 직전과 같은 실패가 또 나오면 더 붙들지 않고 종료한다 (무한 반복 방지)

STATE="${TMPDIR:-/tmp}/trip-mate-pytest-last-fail"

cd "${CLAUDE_PROJECT_DIR:-.}/backend" || exit 0

OUT=$(uv run pytest -q 2>&1)
if [ $? -eq 0 ]; then
  rm -f "$STATE"
  exit 0
fi

# 실행 시간(0.45s 같은 값)은 매번 달라지므로 빼고 지문을 만든다
SIG=$(printf '%s' "$OUT" | sed -E 's/[0-9.]+s//g' | shasum | cut -d' ' -f1)

if [ -f "$STATE" ] && [ "$(cat "$STATE")" = "$SIG" ]; then
  # 같은 실패가 반복됨 → 종료를 허용하고 다음 실행을 위해 기록을 지운다
  rm -f "$STATE"
  exit 0
fi

printf '%s' "$SIG" > "$STATE"
{
  echo "pytest가 실패했습니다. 아래 내용을 보고 고친 뒤 다시 확인하세요."
  echo "(같은 실패가 반복되면 멈추고 무엇이 막혔는지 사용자에게 알리세요.)"
  echo
  printf '%s\n' "$OUT" | tail -n 60
} >&2
exit 2
