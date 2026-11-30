import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { dateRange, parseDateStr, toDateStr } from "./dates.js";
import "./trips.css";

const WEEK = ["일", "월", "화", "수", "목", "금", "토"];

// 장소명 + 눌렀을 때 오른쪽에 뜨는 말풍선(장소명, 사진, 설명 1줄 내외, '...' 더보기)
export function PlaceChip({ place, openKey, setOpenKey, myKey, bubbleLeft = false }) {
  const navigate = useNavigate();
  const location = useLocation();
  const open = openKey === myKey;

  return (
    <div className="cal-item">
      <button
        type="button"
        className="cal-place"
        title={place.title}
        aria-expanded={open}
        onClick={() => setOpenKey(open ? null : myKey)}
      >
        {place.title}
      </button>
      {open && (
        <div className={`cal-bubble ${bubbleLeft ? "cal-bubble-left" : ""}`} role="dialog">
          <div className="fw-semibold mb-1">{place.title}</div>
          {place.firstimage && (
            <div className="position-relative mb-1">
              <img src={place.firstimage} alt={place.title} className="cal-bubble-img" />
              <span className="photo-credit">사진: 한국관광공사</span>
            </div>
          )}
          <p className="cal-bubble-text mb-1">{place.overview}</p>
          {/* 더보기: 장소 상세 페이지로 이동. 상세의 '목록으로'는 지금 화면으로 돌아온다 */}
          <button
            type="button"
            className="btn btn-sm btn-outline-secondary cal-more"
            aria-label="상세 페이지로 이동"
            onClick={() =>
              navigate(`/places/${place.contentid}`, {
                state: { from: location.pathname + location.search },
              })
            }
          >
            ...
          </button>
        </div>
      )}
    </div>
  );
}

// 말풍선이 열려 있을 때 바깥을 누르면 닫는다
export function useBubble() {
  const [openKey, setOpenKey] = useState(null);
  useEffect(() => {
    if (openKey === null) return;
    function close(e) {
      if (!e.target.closest(".cal-item")) setOpenKey(null);
    }
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [openKey]);
  return [openKey, setOpenKey];
}

// 기간에 맞는 캘린더. 한 줄에 7일(일~토). 기간 밖 칸은 비워 둔다.
// startDate / endDate: "YYYY-MM-DD", places: 날짜가 정해진 장소(visit_date)가 들어 있는 목록
export default function TripCalendar({ startDate, endDate, places }) {
  const [openKey, setOpenKey] = useBubble();
  const days = dateRange(startDate, endDate);
  if (days.length === 0) return null;

  // 첫 주의 일요일부터 마지막 주의 토요일까지 칸을 채운다
  const first = parseDateStr(days[0]);
  const last = parseDateStr(days[days.length - 1]);
  const gridStart = new Date(first);
  gridStart.setDate(first.getDate() - first.getDay());
  const cells = [];
  for (const d = new Date(gridStart); d <= last || d.getDay() !== 0; d.setDate(d.getDate() + 1)) {
    cells.push(toDateStr(d));
  }

  const inRange = new Set(days);
  const byDate = {};
  for (const p of places) {
    if (p.visit_date) (byDate[p.visit_date] ??= []).push(p);
  }

  return (
    <div className="cal" aria-label="일정 캘린더">
      {WEEK.map((w) => (
        <div key={w} className="cal-head">
          {w}
        </div>
      ))}
      {cells.map((date, i) => {
        const active = inRange.has(date);
        const d = parseDateStr(date);
        const showMonth = d.getDate() === 1 || date === days[0];
        return (
          <div key={date} className={`cal-cell ${active ? "" : "cal-off"}`}>
            {active && (
              <>
                <div className="cal-date">{showMonth ? `${d.getMonth() + 1}월 ${d.getDate()}일` : d.getDate()}</div>
                {(byDate[date] ?? []).map((p) => (
                  <PlaceChip
                    key={p.contentid}
                    place={p}
                    openKey={openKey}
                    setOpenKey={setOpenKey}
                    myKey={`${date}:${p.contentid}`}
                    bubbleLeft={i % 7 >= 4}
                  />
                ))}
              </>
            )}
          </div>
        );
      })}
    </div>
  );
}
