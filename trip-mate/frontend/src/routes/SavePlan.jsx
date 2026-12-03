import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api.js";
import { toDateStr } from "./dates.js";

const JSON_HEADERS = { "Content-Type": "application/json" };

// AI 일정(plan)을 '새 일정'으로 저장한다.
// 서버는 일정을 만들 때 기간이 꼭 필요하므로, 임시로 '오늘부터 N일'을 넣는다.
// 장소는 일차대로 임시 기간 안의 날짜(1일 차 = 오늘)를 넣는다. 진짜 날짜는 사용자가 '날짜 정하러 가기'에서 정한다.
export default function SavePlan({ plan }) {
  const [saving, setSaving] = useState(false);
  const [result, setResult] = useState(null); // { ok, text, tripId }

  async function save() {
    setSaving(true);
    setResult(null);
    let tripId = null;

    try {
      // 일차 순서대로, 같은 장소는 한 번만
      const days = [...plan.days].sort((a, b) => a.day - b.day);
      const dayOf = new Map(); // contentid → 일차
      for (const d of days) {
        for (const stop of d.stops) {
          if (!dayOf.has(stop.contentid)) dayOf.set(stop.contentid, d.day);
        }
      }

      const lastDay = Math.max(1, ...days.map((d) => d.day));
      const startDate = new Date();
      startDate.setHours(0, 0, 0, 0);
      const endDate = new Date(startDate);
      endDate.setDate(endDate.getDate() + lastDay - 1);
      const dateOf = (day) => {
        const d = new Date(startDate);
        d.setDate(d.getDate() + day - 1);
        return toDateStr(d);
      };
      const name = plan.title.trim().slice(0, 100);
      const startAt = `${toDateStr(startDate)}T00:00:00`;
      const endAt = `${toDateStr(endDate)}T23:50:00`;

      // 1) 새 일정 만들기
      const trip = await api("/api/trips", {
        method: "POST",
        headers: JSON_HEADERS,
        body: JSON.stringify({ name, start_at: startAt, end_at: endAt }),
      });
      tripId = trip.id;

      // 2) 장소 담기
      for (const contentid of dayOf.keys()) {
        await api(`/api/trips/${tripId}/places`, {
          method: "POST",
          headers: JSON_HEADERS,
          body: JSON.stringify({ contentid }),
        });
      }

      // 3) 일차에 맞는 날짜 넣기
      await api(`/api/trips/${tripId}`, {
        method: "PUT",
        headers: JSON_HEADERS,
        body: JSON.stringify({
          name,
          start_at: startAt,
          end_at: endAt,
          places: [...dayOf].map(([contentid, day]) => ({ contentid, visit_date: dateOf(day) })),
        }),
      });

      setResult({ ok: true, text: `'${name}' 일정에 담았어요.`, tripId });
    } catch (e) {
      // 일정만 덩그러니 남지 않게, 만들어진 일정은 지운다
      if (tripId) await api(`/api/trips/${tripId}`, { method: "DELETE" }).catch(() => {});
      setResult({ ok: false, text: e.message });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mt-3">
      <button
        type="button"
        className="btn btn-secondary"
        disabled={saving || result?.ok}
        onClick={save}
      >
        <i className="bi bi-calendar-plus me-2"></i>
        {saving ? "담는 중 . . ." : "내 일정에 추가"}
      </button>

      {result && (
        <div className={`small mt-2 ${result.ok ? "" : "text-danger"}`} role="status">
          {result.text}
          {result.ok && (
            <>
              {" "}
              날짜는 임시로 오늘부터 잡혀 있어요.{" "}
              <Link to={`/trips/${result.tripId}/edit`}>날짜 정하러 가기</Link>
            </>
          )}
        </div>
      )}
    </div>
  );
}
