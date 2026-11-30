import { pad } from "./dates.js";

const MINUTES = ["00", "10", "20", "30", "40", "50"];

// 일시 입력: 날짜 + 시(0~23, 24시간) + 분(00~50, 10분 단위). 한 줄에 모두 들어온다.
// value 는 "YYYY-MM-DDTHH:mm" 글자이고, 날짜를 아직 안 골랐으면 앞 10글자가 비어 있다.
export default function DateTimeField({ label, value, onChange, id }) {
  const date = value.slice(0, 10);
  const hour = value.slice(11, 13) || "09";
  const minute = value.slice(14, 16) || "00";

  function emit(next) {
    const d = next.date ?? date;
    const h = next.hour ?? hour;
    const m = next.minute ?? minute;
    onChange(`${d}T${h}:${m}`);
  }

  return (
    <div>
      <label className="form-label" htmlFor={id}>
        {label}
      </label>
      <div className="datetime-row">
        <input
          id={id}
          type="date"
          className="form-control datetime-date"
          value={date}
          onChange={(e) => emit({ date: e.target.value })}
        />
        <select
          className="form-select datetime-part"
          aria-label={`${label} 시`}
          value={hour}
          onChange={(e) => emit({ hour: e.target.value })}
        >
          {Array.from({ length: 24 }, (_, h) => (
            <option key={h} value={pad(h)}>
              {pad(h)}시
            </option>
          ))}
        </select>
        <select
          className="form-select datetime-part"
          aria-label={`${label} 분`}
          value={minute}
          onChange={(e) => emit({ minute: e.target.value })}
        >
          {MINUTES.map((m) => (
            <option key={m} value={m}>
              {m}분
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
