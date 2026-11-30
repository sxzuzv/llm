import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api.js";

// 상세 화면의 '내 일정에 추가': 만들어 둔 일정을 드롭다운으로 고른다. 날짜는 정하지 않는다.
export default function AddToTrip({ contentid }) {
  const [open, setOpen] = useState(false);
  const [trips, setTrips] = useState(null);
  const [selected, setSelected] = useState("");
  const [loadError, setLoadError] = useState("");
  const [result, setResult] = useState(null); // { ok: boolean, text, tripId }
  const [saving, setSaving] = useState(false);

  async function toggle() {
    const next = !open;
    setOpen(next);
    setResult(null);
    if (!next) return;

    setLoadError("");
    setTrips(null);
    try {
      const list = await api("/api/trips");
      setTrips(list);
      setSelected(list.length > 0 ? String(list[0].id) : "");
    } catch (e) {
      setLoadError(e.message);
    }
  }

  async function add() {
    setSaving(true);
    setResult(null);
    const trip = trips.find((t) => String(t.id) === selected);
    try {
      await api(`/api/trips/${selected}/places`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ contentid }),
      });
      setResult({ ok: true, text: `'${trip.name}' 일정에 담았어요.`, tripId: trip.id });
    } catch (e) {
      setResult({ ok: false, text: e.message });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="text-center mt-4">
      {/* hover 하면 테두리가 진해지고 그림자가 생기며 커서가 손가락 모양이 된다 */}
      <button
        type="button"
        className="btn schedule-btn"
        aria-expanded={open}
        onClick={toggle}
      >
        <i className="bi bi-calendar-plus me-2"></i>내 일정에 추가
      </button>

      {open && (
        <div className="add-trip-panel mx-auto mt-3 text-start">
          {loadError && <div className="text-danger small">{loadError}</div>}

          {!loadError && trips === null && (
            <div className="text-center">
              <div className="spinner-border spinner-border-sm" role="status">
                <span className="visually-hidden">불러오는 중...</span>
              </div>
            </div>
          )}

          {trips && trips.length === 0 && (
            <p className="small mb-0">
              만들어 둔 일정이 없어요.{" "}
              <Link to="/trips/new" className="alert-link">
                먼저 일정을 만들어 주세요
              </Link>
            </p>
          )}

          {trips && trips.length > 0 && (
            <div className="d-flex gap-2">
              <select
                className="form-select"
                aria-label="일정 선택"
                value={selected}
                onChange={(e) => setSelected(e.target.value)}
              >
                {trips.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
              <button type="button" className="btn btn-secondary text-nowrap" disabled={saving} onClick={add}>
                담기
              </button>
            </div>
          )}

          {result && (
            <div className={`small mt-2 ${result.ok ? "" : "text-danger"}`} role="status">
              {result.text}
              {result.ok && (
                <>
                  {" "}
                  <Link to={`/trips/${result.tripId}/edit`}>날짜 정하러 가기</Link>
                </>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
